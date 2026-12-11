# backend/app/api/analyze.py
import logging
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile

from app.core.config import settings
from app.core.security import get_current_user
from app.services.analysis_service import run_analysis, validate_and_save_upload
from app.services.vision_service import analyze_visual_observation, get_visual_observation_history

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/analyze")
async def analyze_image(
    file: UploadFile = File(...),
    model_name: str = Form(default="ResNet50"),
    save: str = Form(default="false"),
    user: dict = Depends(get_current_user),
):
    """
    POST /api/analyze
    - Validates the uploaded image
    - Runs inference with the selected model
    - Prepares a user-scoped history record when save=true
    - Returns prediction + probabilities + Grad-CAM URL before persistence
    - Persists through POST /api/history/{analysis_id}/save
    """
    save_bool = save.lower() in ("true", "1", "yes")
    result = await run_analysis(
        file, model_name, save_bool, user["id"], user["access_token"]
    )
    return result


@router.post("/analyze/chest-xray")
async def analyze_chest_xray(
    file: UploadFile = File(...),
    save: str = Form(default="true"),
    user: dict = Depends(get_current_user),
):
    return await run_analysis(
        file,
        "ChestXRayResNet50",
        save.lower() in ("true", "1", "yes"),
        user["id"],
        user["access_token"],
    )


@router.post("/analyze/brain-mri")
async def analyze_brain_mri(
    file: UploadFile = File(...),
    save: str = Form(default="true"),
    user: dict = Depends(get_current_user),
):
    return await run_analysis(
        file,
        "ResNet50",
        save.lower() in ("true", "1", "yes"),
        user["id"],
        user["access_token"],
    )


@router.post("/analyze/observations")
async def analyze_visual_observations(
    file: UploadFile = File(...),
    scan_type: str = Form(...),
    user: dict = Depends(get_current_user),
):
    if scan_type not in {"chest_xray", "brain_mri"}:
        raise HTTPException(400, "scan_type must be chest_xray or brain_mri.")
    path, _image_id = await validate_and_save_upload(file)
    try:
        return await analyze_visual_observation(
            path.read_bytes(),
            scan_type,
            file.filename or "image",
            user["id"],
            user["access_token"],
        )
    finally:
        path.unlink(missing_ok=True)


@router.get("/observations/history")
async def list_visual_observation_history(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    user: dict = Depends(get_current_user),
):
    return await get_visual_observation_history(
        user["id"], user["access_token"], page, limit
    )
