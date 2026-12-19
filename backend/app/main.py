from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

from app.routes.plans import router as plans_router
from app.routes.memory import router as memory_router
from app.routes.workflow import router as workflow_router
from app.auth import router as auth_router
from app.database import initialize_database
from app.services.hindsight_service import hindsight_service

app = FastAPI(title="BloomClock API", version="0.1.0", description="Cut-flower opening and event batch planning")
frontend_origins = {
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
}
if os.getenv("FRONTEND_ORIGIN", "").strip():
    frontend_origins.add(os.getenv("FRONTEND_ORIGIN", "").strip().rstrip("/"))
app.add_middleware(CORSMiddleware, allow_origins=sorted(frontend_origins), allow_methods=["*"], allow_headers=["*"], allow_credentials=True)
app.include_router(auth_router, prefix="/api")
app.include_router(plans_router, prefix="/api")
app.include_router(workflow_router, prefix="/api")
app.include_router(memory_router, prefix="/api")
# Keep the requested plain REST paths available, while preserving /api paths
# consumed by the existing Vite frontend.
app.include_router(workflow_router)
app.include_router(memory_router)

@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

@app.on_event("startup")
def startup():
    initialize_database()


@app.on_event("shutdown")
async def shutdown():
    await hindsight_service.close()

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "bloomclock"}
