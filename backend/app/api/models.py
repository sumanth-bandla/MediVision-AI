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


@router.get("/models/compare")
async def compare_models(user: dict = Depends(get_current_user)):
    metas = registry.all_metadata()
    # Attach training history if available
    result = []
    for m in metas:
        entry = dict(m)
        history_path = HISTORY_DIR / f"{m['name']}_history.json"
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
    history_path = HISTORY_DIR / f"{model_name}_history.json"
    if not history_path.exists():
        return {"history": [], "message": "No training history found. Train the model first."}
    with open(history_path) as f:
        history = json.load(f)
    return {"history": history, "model_name": model_name}
