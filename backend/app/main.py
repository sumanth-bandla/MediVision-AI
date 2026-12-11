# backend/app/main.py
import logging
import torch
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pathlib import Path

from app.core.config import settings
from app.database.supabase_client import get_supabase
from app.ml.model_registry import registry
from app.api import analyze, history, models as models_api, dashboard

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s — %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("🚀 MediVision AI Backend starting…")
    registry.load_all()
    logger.info(f"✓ {registry.num_loaded()} model(s) loaded")
    yield
    logger.info("⬇ Shutting down MediVision AI Backend")


app = FastAPI(
    title="MediVision AI API",
    version=settings.APP_VERSION,
    description="Medical image analysis API — research use only",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(analyze.router, prefix="/api")
app.include_router(history.router, prefix="/api")
app.include_router(models_api.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")


# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/api/health")
async def health():
    cuda_dev = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    database_status = "not_configured"
    if settings.SUPABASE_URL and settings.SUPABASE_PUBLISHABLE_KEY:
        if settings.SUPABASE_SECRET_KEY:
            try:
                get_supabase().table("analyses").select("id").limit(0).execute()
                database_status = "connected"
            except Exception as exc:
                database_status = (
                    "schema_missing" if getattr(exc, "code", None) == "PGRST205" else "unavailable"
                )
        else:
            database_status = "user_scoped"
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "torch_version": torch.__version__,
        "cuda_available": torch.cuda.is_available(),
        "cuda_device": cuda_dev,
        "models_loaded": registry.num_loaded(),
        "database_status": database_status,
        "vision_observations_configured": bool(settings.GEMINI_API_KEY.strip()),
    }


# ── Serve Grad-CAM images (dev mode) ──────────────────────────────────────────
@app.get("/api/gradcam/{image_id}")
async def serve_gradcam(image_id: str):
    try:
        canonical_id = str(uuid.UUID(image_id))
    except ValueError:
        return JSONResponse(status_code=404, content={"detail": "Heatmap not found"})
    image_path = settings.GRADCAM_OUTPUT_DIR / f"{canonical_id}.jpg"
    if image_path.is_file():
        return FileResponse(image_path, media_type="image/jpeg")
    return JSONResponse(status_code=404, content={"detail": "Heatmap not found"})


# ── Global error handler ──────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_error_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
