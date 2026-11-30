# backend/app/api/history.py
import logging
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from fastapi import HTTPException

from app.core.security import get_current_user
from app.services.analysis_service import (
    get_user_history, get_analysis_by_id, delete_analysis
)
from app.services.report_service import generate_analysis_pdf
from app.database.supabase_client import get_supabase

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/history")
async def list_history(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    model: str | None = Query(default=None),
    user: dict = Depends(get_current_user),
):
    return await get_user_history(user["id"], page, limit, model)


@router.get("/history/{analysis_id}")
async def get_history_item(analysis_id: str, user: dict = Depends(get_current_user)):
    return await get_analysis_by_id(analysis_id, user["id"])


@router.delete("/history/{analysis_id}")
async def delete_history_item(analysis_id: str, user: dict = Depends(get_current_user)):
    await delete_analysis(analysis_id, user["id"])
    return {"message": "Analysis deleted"}


@router.post("/reports/generate")
async def generate_report(
    body: dict,
    user: dict = Depends(get_current_user),
):
    analysis_id = body.get("analysis_id")
    analysis = await get_analysis_by_id(analysis_id, user["id"])
    pdf_bytes = generate_analysis_pdf(analysis)
    try:
        get_supabase().table("report_generations").insert({
            "analysis_id": analysis_id,
            "user_id": user["id"],
        }).execute()
    except Exception as e:
        logger.exception("Failed to record report generation")
        raise HTTPException(
            status_code=503,
            detail="Report was generated but could not be recorded. Check the Supabase schema and database key.",
        ) from e
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="medivision-report-{analysis_id[:8]}.pdf"'},
    )
