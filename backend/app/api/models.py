# backend/app/api/models.py
import json
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from app.core.security import get_current_user
from app.ml.model_registry import registry
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

HISTORY_DIR = settings.CHECKPOINT_DIR


@router.get("/models")
async def list_models(user: dict = Depends(get_current_user)):
    return registry.all_metadata()


@router.get("/models/status")
async def model_status(user: dict = Depends(get_current_user)):
    models = registry.all_metadata()
    return {
        "models_loaded": registry.num_loaded(),
        "vision_observations": {
            "provider": "Google Gemini",
            "model": settings.GEMINI_MODEL,
            "configured": bool(settings.GEMINI_API_KEY.strip()),
            "reason": None if settings.GEMINI_API_KEY.strip() else (
                "Set GEMINI_API_KEY in backend/.env to enable visual observations."
            ),
        },
        "models": [
            {
                "name": model["name"],
                "display_name": model["display_name"],
                "dataset": model["dataset"],
                "status": model["status"],
                "reason": model.get("reason"),
                "checkpoint_path": model.get("checkpoint_path"),
                "classes": model["classes"],
            }
            for model in models
        ],
    }


@router.get("/models/compare")
async def compare_models(user: dict = Depends(get_current_user)):
    metas = registry.all_metadata()
    # Attach training history if available
    result = []
    for m in metas:
        entry = dict(m)
        history_filename = (
            f"{m['name']}_chest_xray_history.json"
            if m["name"] == "ChestXRayResNet50"
            else f"{m['name']}_history.json"
        )
        history_path = HISTORY_DIR / history_filename
        if history_path.exists():
            with open(history_path) as f:
                entry["training_history"] = json.load(f)
        result.append(entry)
    return result


@router.get("/models/{model_name}/history")
async def model_training_history(
    model_name: str,
    user: dict = Depends(get_current_user),
):
    history_filename = (
        f"{model_name}_chest_xray_history.json"
        if model_name == "ChestXRayResNet50"
        else f"{model_name}_history.json"
    )
    history_path = HISTORY_DIR / history_filename
    if not history_path.exists():
        return {"history": [], "message": "No training history found. Train the model first."}
    with open(history_path) as f:
        history = json.load(f)
    return {"history": history, "model_name": model_name}
