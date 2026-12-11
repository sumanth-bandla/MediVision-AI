# backend/app/api/dashboard.py
import logging
from fastapi import APIRouter, Depends, HTTPException
from app.core.security import get_current_user
from app.database.supabase_client import get_user_supabase
from app.ml.model_registry import registry

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/dashboard/stats")
async def dashboard_stats(user: dict = Depends(get_current_user)):
    try:
        with get_user_supabase(user["access_token"]) as supa:

            # Counts
            total_q = supa.table("analyses").select("id", count="exact").eq("user_id", user["id"]).execute()
            total = total_q.count or 0

            report_q = supa.table("report_generations").select("id", count="exact").eq("user_id", user["id"]).execute()
            report_count = report_q.count or 0

            # Class distribution for this user
            all_items = supa.table("analyses").select("predicted_class, model_name").eq("user_id", user["id"]).execute()
            class_dist: dict[str, int] = {}
            model_usage: dict[str, int] = {}
            for row in (all_items.data or []):
                cls = row.get("predicted_class", "unknown")
                class_dist[cls] = class_dist.get(cls, 0) + 1
                mn = row.get("model_name", "unknown")
                model_usage[mn] = model_usage.get(mn, 0) + 1

            # Recent 5
            recent_q = supa.table("analyses").select("*").eq("user_id", user["id"]).order("created_at", desc=True).limit(5).execute()

            return {
                "total_images_analyzed": total,
                "total_analyses": total,
                "total_reports_generated": report_count,
                "models_available": registry.num_loaded(),
                "recent_predictions": recent_q.data or [],
                "class_distribution": class_dist,
                "model_usage": model_usage,
            }
    except Exception as e:
        logger.exception("Dashboard stats query failed")
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable or its schema has not been installed.",
        ) from e


@router.get("/dataset/info")
async def dataset_info(user: dict = Depends(get_current_user)):
    return {
        "brain_tumor": {
            "name": "Brain Tumor MRI Dataset",
            "num_classes": 4,
            "classes": ["glioma", "meningioma", "notumor", "pituitary"],
            "total_images": 7000,
            "train_images": 5600,
            "test_images": 1600,
            "image_size": [224, 224],
            "balanced": True,
        },
        "skin_lesion": {
            "name": "HAM10000 Skin Lesion Dataset",
            "num_classes": 7,
            "classes": ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"],
            "total_images": 10015,
            "image_size": [224, 224],
            "balanced": False,
        },
        "chest_xray": {
            "name": "Chest X-ray Dataset",
            "num_classes": 2,
            "classes": ["NORMAL", "PNEUMONIA"],
            "total_images": 5856,
            "train_images": 5216,
            "validation_images": 16,
            "test_images": 624,
            "image_size": [224, 224],
            "balanced": False,
        }
    }


@router.get("/dataset/distribution")
async def class_distribution(user: dict = Depends(get_current_user)):
    return {
        "brain_tumor": {
            "glioma": {"train": 1400, "test": 400},
            "meningioma": {"train": 1400, "test": 400},
            "notumor": {"train": 1400, "test": 400},
            "pituitary": {"train": 1400, "test": 400},
        },
        "skin_lesion": {
            "nv": 6705, "mel": 1113, "bkl": 1099,
            "bcc": 514, "akiec": 327, "vasc": 142, "df": 115,
        },
        "chest_xray": {
            "NORMAL": {"train": 1341, "validation": 8, "test": 234},
            "PNEUMONIA": {"train": 3875, "validation": 8, "test": 390},
        }
    }
