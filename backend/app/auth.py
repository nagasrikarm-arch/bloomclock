"""Opaque, revocable browser sessions and password authentication."""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator

from app.database import connect
from app.origins import allowed_frontend_origins

router = APIRouter(prefix="/auth", tags=["authentication"])
COOKIE = "bloomclock_session"
PERSISTENT_SESSION_DAYS = 90
BROWSER_SESSION_HOURS = 24
PERSISTENT_RENEWAL_WINDOW = timedelta(days=30)
BROWSER_RENEWAL_WINDOW = timedelta(hours=12)


def owner_id(request):
    value = getattr(request.state, "user_id", None)
    if value is None:
        raise HTTPException(401, "Authentication required")
    return value


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    remember_me: bool = True

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value


def _password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    result = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${result.hex()}"


def _password_matches(password: str, encoded: str) -> bool:
    try:
        algorithm, salt, _ = encoded.split("$")
        return algorithm == "scrypt" and hmac.compare_digest(encoded, _password_hash(password, bytes.fromhex(salt)))
    except (ValueError, TypeError):
        return False


def _session_lifetime(persistent: bool) -> timedelta:
    if persistent:
        return timedelta(days=PERSISTENT_SESSION_DAYS)
    return timedelta(hours=BROWSER_SESSION_HOURS)


def _new_session(user_id: int, persistent: bool):
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + _session_lifetime(persistent)
    with connect() as db:
        db.execute(
            "INSERT INTO sessions(token_hash,user_id,csrf_token,expires_at,persistent) VALUES(?,?,?,?,?)",
            (hashlib.sha256(token.encode()).hexdigest(), user_id, csrf, expires.isoformat(), int(persistent)),
        )
        db.execute("DELETE FROM sessions WHERE expires_at < ?", (datetime.now(timezone.utc).isoformat(),))
    return token, csrf, expires


def _check_rate_limit(request: Request):
    address = request.client.host if request.client else "unknown"
    key = hashlib.sha256(address.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT window_started,attempts FROM auth_rate_limits WHERE ip_hash=?", (key,)).fetchone()
        if row and now - datetime.fromisoformat(row["window_started"]) < timedelta(minutes=15):
            if row["attempts"] >= 10:
                raise HTTPException(429, "Too many authentication attempts. Try again in 15 minutes.")
            db.execute("UPDATE auth_rate_limits SET attempts=attempts+1 WHERE ip_hash=?", (key,))
        else:
            db.execute("INSERT INTO auth_rate_limits(ip_hash,window_started,attempts) VALUES(?,?,1) ON CONFLICT(ip_hash) DO UPDATE SET window_started=excluded.window_started,attempts=1",
                       (key, now.isoformat()))


def _check_origin(request: Request):
    origin = request.headers.get("origin", "").rstrip("/")
    if origin and origin not in allowed_frontend_origins():
        raise HTTPException(403, "Origin not allowed")


def _set_cookie(
    response: Response,
    token: str,
    persistent: bool = True,
    expires_at: datetime | None = None,
):
    production = os.getenv("COOKIE_SECURE", "true").lower() == "true"
    lifetime = _session_lifetime(persistent)
    max_age = int(lifetime.total_seconds()) if persistent else None
    expires = (expires_at or datetime.now(timezone.utc) + lifetime) if persistent else None
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=production,
        samesite="lax",
        max_age=max_age,
        expires=expires,
        path="/",
        domain=os.getenv("COOKIE_DOMAIN") or None,
    )


def current_user(request: Request, response: Response):
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "Authentication required")
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    with connect() as db:
        row = db.execute(
            "SELECT u.id,u.email,s.csrf_token,s.expires_at,s.persistent "
            "FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=?",
            (token_hash,),
        ).fetchone()
        if row and datetime.fromisoformat(row["expires_at"]) <= now:
            db.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash,))
            row = None
    if not row:
        response.delete_cookie(
            COOKIE,
            path="/",
            domain=os.getenv("COOKIE_DOMAIN") or None,
            secure=os.getenv("COOKIE_SECURE", "true").lower() == "true",
            httponly=True,
            samesite="lax",
        )
        raise HTTPException(401, "Session expired")
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        supplied = request.headers.get("x-csrf-token", "")
        origin = request.headers.get("origin", "")
        if not hmac.compare_digest(supplied, row["csrf_token"]) or (
            origin and origin.rstrip("/") not in allowed_frontend_origins()
        ):
            raise HTTPException(403, "CSRF validation failed")
    persistent = bool(row["persistent"])
    renewal_window = PERSISTENT_RENEWAL_WINDOW if persistent else BROWSER_RENEWAL_WINDOW
    expires = datetime.fromisoformat(row["expires_at"])
    renewal_now = datetime.now(timezone.utc)
    if expires <= renewal_now + renewal_window:
        expires = renewal_now + _session_lifetime(persistent)
        with connect() as db:
            db.execute("UPDATE sessions SET expires_at=? WHERE token_hash=?", (expires.isoformat(), token_hash))
        _set_cookie(response, token, persistent, expires_at=expires)
    request.state.user_id = row["id"]
    return {"id": row["id"], "email": row["email"], "csrf_token": row["csrf_token"]}


def _establish(response: Response, user_id: int, persistent: bool):
    token, csrf, expires = _new_session(user_id, persistent)
    _set_cookie(response, token, persistent, expires_at=expires)
    return {"csrf_token": csrf}


@router.post("/register", status_code=201)
def register(payload: Credentials, request: Request, response: Response):
    _check_origin(request)
    _check_rate_limit(request)
    encoded = _password_hash(payload.password)
    try:
        with connect() as db:
            cursor = db.execute("INSERT INTO users(email,password_hash) VALUES(?,?)", (payload.email, encoded))
            user_id = cursor.lastrowid
    except Exception as exc:
        if "UNIQUE" in str(exc).upper():
            raise HTTPException(409, "An account with this email already exists") from None
        raise
    return {
        "user": {"id": user_id, "email": payload.email},
        **_establish(response, user_id, payload.remember_me),
    }


@router.post("/login")
def login(payload: Credentials, request: Request, response: Response):
    _check_origin(request)
    _check_rate_limit(request)
    with connect() as db:
        row = db.execute("SELECT id,email,password_hash FROM users WHERE email=?", (payload.email,)).fetchone()
    if not row:
        _password_hash(payload.password, bytes(16))
    if not row or not _password_matches(payload.password, row["password_hash"]):
        raise HTTPException(401, "Email or password is incorrect")
    return {
        "user": {"id": row["id"], "email": row["email"]},
        **_establish(response, row["id"], payload.remember_me),
    }


@router.get("/session")
def session(user=Depends(current_user)):
    return {"user": {"id": user["id"], "email": user["email"]}, "csrf_token": user["csrf_token"]}


@router.post("/logout")
def logout(request: Request, response: Response, user=Depends(current_user)):
    token = request.cookies.get(COOKIE)
    if token:
        with connect() as db:
            db.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))
    response.delete_cookie(COOKIE, path="/", domain=os.getenv("COOKIE_DOMAIN") or None,
                           secure=os.getenv("COOKIE_SECURE", "true").lower() == "true",
                           httponly=True, samesite="lax")
    return {"ok": True}
