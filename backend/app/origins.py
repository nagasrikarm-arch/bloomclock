import os


DEFAULT_FRONTEND_ORIGINS = {
    "https://bloomclock.vercel.app",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}


def allowed_frontend_origins() -> set[str]:
    origins = set(DEFAULT_FRONTEND_ORIGINS)
    for variable in ("FRONTEND_ORIGINS", "FRONTEND_ORIGIN"):
        origins.update(
            origin.strip().rstrip("/")
            for origin in os.getenv(variable, "").split(",")
            if origin.strip()
        )
    return origins
