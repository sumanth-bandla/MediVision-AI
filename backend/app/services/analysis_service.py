# backend/app/services/analysis_service.py
import uuid
import shutil
import os
import logging
from pathlib import Path
from datetime import datetime, timezone

from fastapi import UploadFile, HTTPException
from PIL import Image

from app.ml.model_registry import registry
from app.core.config import settings
from app.database.supabase_client import get_supabase

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "BMP", "TIFF", "WEBP", "GIF"}
MAX_SIZE_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


async def validate_and_save_upload(file: UploadFile) -> tuple[Path, str]:
    """Validate upload, save to temp dir, return (path, image_id)."""
    image_id = str(uuid.uuid4())
    ext = Path(file.filename or "image.jpg").suffix.lower() or ".jpg"
    settings.TEMP_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = settings.TEMP_UPLOAD_DIR / f"{image_id}{ext}"

    total = 0
    with open(dest, "wb") as f:
        while chunk := await file.read(65536):
            total += len(chunk)
            if total > MAX_SIZE_BYTES:
                dest.unlink(missing_ok=True)
                raise HTTPException(413, f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit.")
            f.write(chunk)

    # Validate it opens as an image
    try:
        with Image.open(dest) as img:
            if img.format not in ALLOWED_IMAGE_FORMATS:
                raise HTTPException(
                    400,
                    "Unsupported image format. Use JPEG, PNG, BMP, TIFF, WEBP, or GIF.",
                )
            if img.width * img.height > 40_000_000:
                raise HTTPException(413, "Image dimensions are too large to process.")
            img.verify()
    except HTTPException:
        dest.unlink(missing_ok=True)
        raise
    except Exception:
        dest.unlink(missing_ok=True)
        raise HTTPException(400, "File is not a valid image.")

    return dest, image_id


async def run_analysis(
    file: UploadFile,
    model_name: str,
    save: bool,
    user_id: str,
) -> dict:
    """Full pipeline: validate → inference → optional save → return result."""
    if model_name not in registry.model_names:
        raise HTTPException(400, f"Unknown model: {model_name}.")

    if not registry.is_loaded(model_name):
        dataset_name = registry.get_metadata(model_name)["dataset"]
        raise HTTPException(
            503,
            f"The {dataset_name} model is not trained yet. Train its matching model using the ML pipeline.",
        )

    path, image_id = await validate_and_save_upload(file)

    try:
        image = Image.open(path).convert("RGB")
        result = registry.predict(model_name, image, generate_gradcam=True)
        result["id"] = str(uuid.uuid4())
        result["image_id"] = image_id
        result["original_filename"] = file.filename or "image"
        result["created_at"] = datetime.now(timezone.utc).isoformat()
        result["user_id"] = user_id

        # Upload Grad-CAM to Supabase storage if available
        if save and "gradcam_path" in result:
            try:
                supa = get_supabase()
                gcam_path = Path(result["gradcam_path"])
                storage_path = f"{user_id}/gradcam/{image_id}.jpg"
                with open(gcam_path, "rb") as f:
                    supa.storage.from_("gradcam").upload(storage_path, f, {"content-type": "image/jpeg"})
                public_url = supa.storage.from_("gradcam").get_public_url(storage_path)
                result["gradcam_url"] = public_url
            except Exception as e:
                logger.warning(f"Grad-CAM upload failed: {e}")
                result["gradcam_url"] = None
        elif "gradcam_path" in result:
            # Serve locally (dev mode)
            result["gradcam_url"] = f"/api/gradcam/{image_id}"

        # Persist to database
        if save:
            try:
                supa = get_supabase()
                supa.table("analyses").insert({
                    "id": result["id"],
                    "user_id": user_id,
                    "model_name": model_name,
                    "image_id": image_id,
                    "original_filename": result["original_filename"],
                    "predicted_class": result["predicted_class"],
                    "predicted_label": result["predicted_label"],
                    "confidence": result["confidence"],
                    "probabilities": result["probabilities"],
                    "gradcam_url": result.get("gradcam_url"),
                    "inference_time_ms": result["inference_time_ms"],
                    "dataset": result["dataset"],
                    "disclaimer": result["disclaimer"],
                    "created_at": result["created_at"],
                }).execute()
            except Exception as e:
                logger.exception("Failed to save analysis to the database")
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "The image was analyzed, but the result could not be saved. "
                        "Check that the Supabase schema has been applied and the "
                        "backend database key has insert access."
                    ),
                ) from e

        return result
    finally:
        path.unlink(missing_ok=True)


async def get_user_history(user_id: str, page: int = 1, limit: int = 10, model: str | None = None) -> dict:
    try:
        supa = get_supabase()
        query = supa.table("analyses").select("*", count="exact").eq("user_id", user_id)
        if model:
            query = query.eq("model_name", model)
        query = query.order("created_at", desc=True).range((page - 1) * limit, page * limit - 1)
        result = query.execute()
        return {"items": result.data, "total": result.count or 0, "page": page, "limit": limit}
    except Exception as e:
        logger.exception("Failed to load analysis history")
        raise HTTPException(503, "Database is unavailable or its schema has not been installed.") from e


async def get_analysis_by_id(analysis_id: str, user_id: str) -> dict:
    try:
        supa = get_supabase()
        result = supa.table("analyses").select("*").eq("id", analysis_id).eq("user_id", user_id).maybe_single().execute()
    except Exception as e:
        logger.exception("Failed to load saved analysis")
        raise HTTPException(503, "Database is unavailable or its schema has not been installed.") from e
    if not result.data:
        raise HTTPException(404, "Analysis not found")
    return result.data


async def delete_analysis(analysis_id: str, user_id: str):
    try:
        supa = get_supabase()
        result = supa.table("analyses").delete().eq("id", analysis_id).eq("user_id", user_id).execute()
    except Exception as e:
        logger.exception("Failed to delete saved analysis")
        raise HTTPException(503, "Database is unavailable or its schema has not been installed.") from e
    if not result.data:
        raise HTTPException(404, "Analysis not found or not authorized")
