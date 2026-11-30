# backend/app/api/analyze.py
import uuid
import logging
from fastapi import APIRouter, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse

from app.core.security import get_current_user
from app.services.analysis_service import run_analysis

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
    - Optionally saves to database
    - Returns prediction + probabilities + Grad-CAM URL
    """
    save_bool = save.lower() in ("true", "1", "yes")
    result = await run_analysis(file, model_name, save_bool, user["id"])
    return result
