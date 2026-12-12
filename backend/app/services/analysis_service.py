# backend/app/services/analysis_service.py
import uuid
import logging
import re
from pathlib import Path
from datetime import datetime, timezone

from fastapi import UploadFile, HTTPException
from PIL import Image

from app.ml.model_registry import registry
from app.core.config import settings
from app.database.supabase_client import get_user_supabase
from app.services.pending_analysis_store import pending_analyses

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
            if img.width < 32 or img.height < 32:
                raise HTTPException(400, "Image dimensions must be at least 32 x 32 pixels.")
            if img.width > 8192 or img.height > 8192 or img.width * img.height > 40_000_000:
                raise HTTPException(413, "Image dimensions are too large to process.")
            img.verify()
    except HTTPException:
        dest.unlink(missing_ok=True)
        raise
    except Exception:
        dest.unlink(missing_ok=True)
        raise HTTPException(400, "File is not a valid image.")

    return dest, image_id


def validate_scan_filename(filename: str, model_name: str) -> None:
    """Reject clear filename/type contradictions; raster pixels alone cannot prove modality."""
    normalized = re.sub(r"[^a-z0-9]+", " ", Path(filename).stem.lower())
    compact = normalized.replace(" ", "")
    brain_hints = {"brain", "mri", "glioma", "meningioma", "pituitary", "tumor", "tumour"}
    chest_hints = {"chest", "xray", "cxr", "pneumonia", "lung", "lungs"}
    brain_named = any(
        re.search(rf"\b{re.escape(hint)}\b", normalized) or hint in compact
        for hint in brain_hints
    )
    chest_named = any(
        re.search(rf"\b{re.escape(hint)}\b", normalized) or hint in compact
        for hint in chest_hints
    )

    if brain_named and chest_named:
        raise HTTPException(
            status_code=422,
            detail=(
                "The filename contains conflicting scan-type hints. Verify the scan type "
                "and use the matching Brain MRI or Chest X-ray option."
            ),
        )
    if model_name == "ChestXRayResNet50" and brain_named:
        raise HTTPException(
            status_code=422,
            detail=(
                "The filename suggests a Brain MRI, but Chest X-ray is selected. "
                "Select the matching scan type before analysis."
            ),
        )
    if model_name != "ChestXRayResNet50" and chest_named:
        raise HTTPException(
            status_code=422,
            detail=(
                "The filename suggests a Chest X-ray, but Brain MRI is selected. "
                "Select the matching scan type before analysis."
            ),
        )


async def run_analysis(
    file: UploadFile,
    model_name: str,
    save: bool,
    user_id: str,
    access_token: str,
) -> dict:
    """Validate and infer; persistence is a separate authenticated request."""
    normalized_name = registry.normalize_model_name(model_name)
    if normalized_name is None:
        raise HTTPException(400, f"Unknown model: {model_name}.")
    model_name = normalized_name
    validate_scan_filename(file.filename or "", model_name)

    if not registry.is_loaded(model_name):
        metadata = registry.get_metadata(model_name)
        raise HTTPException(
            503,
            metadata["reason"],
        )

    path, image_id = await validate_and_save_upload(file)

    try:
        image = Image.open(path).convert("RGB")
        result = registry.predict(model_name, image, generate_gradcam=True)
        result["id"] = str(uuid.uuid4())
        result["model_name"] = model_name
        result["scan_type"] = (
            "chest_xray" if model_name == "ChestXRayResNet50" else "brain_mri"
        )
        result["image_id"] = image_id
        result["original_filename"] = file.filename or "image"
        result["created_at"] = datetime.now(timezone.utc).isoformat()
        result["user_id"] = user_id

        gradcam_path = result.pop("gradcam_path", None)
        if gradcam_path:
            candidate = Path(gradcam_path).resolve()
            output_dir = settings.GRADCAM_OUTPUT_DIR.resolve()
            if candidate.parent == output_dir and candidate.is_file():
                result["gradcam_url"] = f"/api/gradcam/{candidate.stem}"
                result["gradcam_status"] = "ready"
            else:
                result["gradcam_status"] = "unavailable"
                result["gradcam_message"] = "Grad-CAM image could not be retrieved."
        else:
            result["gradcam_status"] = "unavailable"
            result.setdefault(
                "gradcam_message",
                "Grad-CAM could not be generated for this image.",
            )

        if save:
            pending_analyses.put(
                user_id,
                result["id"],
                _analysis_record(result, user_id),
            )
            result["history_saved"] = False
            result["history_status"] = "pending"
            result["history_message"] = "Analysis complete. Saving to history..."
        else:
            result["history_saved"] = False
            result["history_status"] = "not_requested"

        return result
    finally:
        path.unlink(missing_ok=True)


def _analysis_record(result: dict, user_id: str) -> dict:
    model_name = result["model_name"]
    scan_type = result["scan_type"]
    findings = {
        "predicted_label": result["predicted_label"],
        "probabilities": result["probabilities"],
        "dataset": result["dataset"],
        "disclaimer": result["disclaimer"],
    }
    return {
        "id": result["id"],
        "user_id": user_id,
        "model_name": model_name,
        "scan_type": scan_type,
        "image_id": result["image_id"],
        "image_path": result.get("image_path"),
        "image_filename": result["original_filename"],
        "original_filename": result["original_filename"],
        "prediction": result["predicted_class"],
        "predicted_class": result["predicted_class"],
        "predicted_label": result["predicted_label"],
        "findings": findings,
        "confidence": result["confidence"],
        "probabilities": result["probabilities"],
        "gradcam_url": result.get("gradcam_url"),
        "inference_time_ms": result["inference_time_ms"],
        "dataset": result["dataset"],
        "disclaimer": result["disclaimer"],
        "ai_provider": "PyTorch",
        "analysis_status": "completed",
        "created_at": result["created_at"],
    }


def _save_error(exc: Exception, action: str = "save") -> HTTPException:
    error_code = getattr(exc, "code", None)
    if error_code in {"PGRST205", "42P01"}:
        detail = (
            "PostgREST cannot find public.analyses in its schema cache. In this same "
            "Supabase project, verify that to_regclass('public.analyses') is not null "
            "and public is exposed in Data API settings. If both are correct, run "
            "NOTIFY pgrst, 'reload config'; followed by "
            "NOTIFY pgrst, 'reload schema'; in the SQL Editor, wait for the statements "
            "to finish, then retry. If the error persists, confirm the SQL Editor and "
            "this API URL belong to the same project."
        )
    elif error_code == "42501":
        if action == "save":
            detail = (
                "Supabase denied this user's write. Apply the authenticated grants and "
                "RLS policies from docs/supabase_schema.sql."
            )
        else:
            detail = (
                "Supabase denied this user's access. Check the authenticated grants and "
                "ownership RLS policies from docs/supabase_schema.sql."
            )
    elif error_code == "PGRST204":
        detail = (
            "The Supabase analyses table is missing an application column. "
            "Apply the latest docs/supabase_schema.sql."
        )
    elif error_code == "23503":
        detail = "The authenticated user does not exist in this Supabase project."
    elif error_code == "PGRST102":
        detail = "Supabase rejected the analysis JSON. Check the installed schema version."
    else:
        detail = (
            "Could not save the analysis. Check Supabase URL/publishable-key configuration, "
            "network access, schema, and user RLS permissions."
        )
    status_code = 403 if error_code == "42501" else 503
    return HTTPException(status_code=status_code, detail=detail)


def save_analysis_record(record: dict, access_token: str) -> None:
    user_id = record["user_id"]
    analysis_id = record["id"]
    try:
        with get_user_supabase(access_token) as supa:
            existing = (
                supa.table("analyses")
                .select("id")
                .eq("id", analysis_id)
                .eq("user_id", user_id)
                .maybe_single()
                .execute()
            )
            if existing.data:
                return
            supa.table("analyses").insert(record).execute()
    except Exception as exc:
        if getattr(exc, "code", None) == "23505":
            try:
                with get_user_supabase(access_token) as supa:
                    existing = (
                        supa.table("analyses")
                        .select("id")
                        .eq("id", analysis_id)
                        .eq("user_id", user_id)
                        .maybe_single()
                        .execute()
                    )
                if existing.data:
                    return
            except Exception as verify_exc:
                logger.exception(
                    "Could not verify duplicate analysis save (Supabase code=%s)",
                    getattr(verify_exc, "code", None),
                )
                raise _save_error(verify_exc) from verify_exc
        logger.exception("Analysis save failed (Supabase code=%s)", getattr(exc, "code", None))
        raise _save_error(exc) from exc


async def retry_save_analysis(analysis_id: str, user_id: str, access_token: str) -> dict:
    record = pending_analyses.get(user_id, analysis_id)
    if record is None:
        try:
            with get_user_supabase(access_token) as supa:
                existing = (
                    supa.table("analyses")
                    .select("id")
                    .eq("id", analysis_id)
                    .eq("user_id", user_id)
                    .maybe_single()
                    .execute()
                )
        except Exception as exc:
            logger.exception(
                "Could not verify an already-saved analysis (Supabase code=%s)",
                getattr(exc, "code", None),
            )
            raise _save_error(exc) from exc
        if existing.data:
            return {
                "analysis_id": analysis_id,
                "history_saved": True,
                "history_status": "saved",
                "history_message": "Analysis is already saved to history.",
            }
        raise HTTPException(
            status_code=404,
            detail=(
                "This analysis is no longer available for retry. The result remains on screen; "
                "run the analysis again to create a new save attempt."
            ),
        )
    save_analysis_record(record, access_token)
    pending_analyses.discard(user_id, analysis_id)
    return {
        "analysis_id": analysis_id,
        "history_saved": True,
        "history_status": "saved",
        "history_message": "Analysis saved to history.",
    }


async def get_user_history(
    user_id: str,
    access_token: str,
    page: int = 1,
    limit: int = 10,
    model: str | None = None,
) -> dict:
    try:
        with get_user_supabase(access_token) as supa:
            query = supa.table("analyses").select("*", count="exact").eq("user_id", user_id)
            if model:
                query = query.eq("model_name", model)
            query = query.order("created_at", desc=True).range((page - 1) * limit, page * limit - 1)
            result = query.execute()
            return {"items": result.data, "total": result.count or 0, "page": page, "limit": limit}
    except Exception as e:
        logger.exception("Failed to load analysis history")
        raise _save_error(e, action="read") from e


async def get_analysis_by_id(analysis_id: str, user_id: str, access_token: str) -> dict:
    try:
        with get_user_supabase(access_token) as supa:
            result = (
                supa.table("analyses")
                .select("*")
                .eq("id", analysis_id)
                .eq("user_id", user_id)
                .maybe_single()
                .execute()
            )
    except Exception as e:
        logger.exception("Failed to load saved analysis")
        raise _save_error(e, action="read") from e
    if not result.data:
        raise HTTPException(404, "Analysis not found")
    return result.data


async def delete_analysis(analysis_id: str, user_id: str, access_token: str):
    try:
        with get_user_supabase(access_token) as supa:
            result = supa.table("analyses").delete().eq("id", analysis_id).eq("user_id", user_id).execute()
    except Exception as e:
        logger.exception("Failed to delete saved analysis")
        raise _save_error(e, action="delete") from e
    if not result.data:
        raise HTTPException(404, "Analysis not found or not authorized")
