"""
Facial Attendance System — FastAPI Backend
==========================================
Entry point: uvicorn app.main:app
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.config import get_settings
from app.database import engine
from app.models import *  # noqa — import all models so SQLAlchemy sees them
from app.routers import auth, attendance, cameras, employees, recognition, reports

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────────
    logger.info("Starting Facial Attendance System…")

    # Ensure upload directory exists
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)

    # Pre-load InsightFace model (avoids cold start on first request)
    try:
        from app.services.face_recognition import get_face_service
        svc = get_face_service()
        _ = svc.app  # triggers model load
        logger.info("InsightFace model ready.")
    except Exception as exc:
        logger.warning("InsightFace pre-load failed: %s", exc)

    yield

    # ── Shutdown ─────────────────────────────────────────────────────────────
    await engine.dispose()
    logger.info("Shutdown complete.")


app = FastAPI(
    title="Facial Attendance System API",
    description=(
        "Real-time facial recognition attendance system.\n\n"
        "## Authentication\n"
        "Use `POST /auth/login` to get a JWT Bearer token.\n"
        "Include it as `Authorization: Bearer <token>` on all protected endpoints."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── Middleware ───────────────────────────────────────────────────────────────

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Static file serving (uploaded photos) ───────────────────────────────────

uploads_path = Path(settings.upload_dir)
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")

# ─── Routers ─────────────────────────────────────────────────────────────────

app.include_router(auth.router, prefix="/api/v1")
app.include_router(employees.router, prefix="/api/v1")
app.include_router(attendance.router, prefix="/api/v1")
app.include_router(recognition.router, prefix="/api/v1")
app.include_router(cameras.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")


# ─── Health check ────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"], summary="System health check")
async def health():
    return {
        "status": "ok",
        "environment": settings.environment,
        "version": "1.0.0",
    }
