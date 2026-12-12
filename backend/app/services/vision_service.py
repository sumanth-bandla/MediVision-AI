"""Optional Gemini visual observations, kept separate from classifier results."""
from __future__ import annotations

import base64
import io
import json
import logging
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import HTTPException
from PIL import Image
from pydantic import BaseModel, Field, ValidationError

from app.core.config import settings
from app.database.supabase_client import get_user_supabase

logger = logging.getLogger(__name__)

VISION_DISCLAIMER = (
    "AI-generated research observations only. This is not a diagnosis or a "
    "clinically validated result. Have medical images reviewed by a qualified "
    "radiologist; do not make care decisions from this output."
)

OBSERVATION_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "summary": {"type": "STRING"},
        "image_quality": {"type": "STRING"},
        "observations": {"type": "ARRAY", "items": {"type": "STRING"}},
        "possible_abnormalities": {"type": "ARRAY", "items": {"type": "STRING"}},
        "limitations": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": [
        "summary",
        "image_quality",
        "observations",
        "possible_abnormalities",
        "limitations",
    ],
}


class VisualObservation(BaseModel):
    summary: str = Field(min_length=1, max_length=2000)
    image_quality: str = Field(min_length=1, max_length=500)
    observations: list[str] = Field(max_length=20)
    possible_abnormalities: list[str] = Field(max_length=20)
    limitations: list[str] = Field(max_length=20)


def _prepare_image(image_bytes: bytes) -> tuple[str, str]:
    try:
        with Image.open(io.BytesIO(image_bytes)) as source:
            image = source.convert("RGB")
            image.thumbnail((1280, 1280))
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=88, optimize=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Uploaded file is not a readable image.") from exc
    return base64.b64encode(output.getvalue()).decode("ascii"), "image/jpeg"


def _prompt_for(scan_type: str) -> str:
    modality = "chest radiograph" if scan_type == "chest_xray" else "brain MRI"
    return (
        f"Provide cautious preliminary visual observations of this {modality} for "
        "research and education only. Do not diagnose, classify a disease as "
        "confirmed, assign confidence or probabilities, or recommend treatment. "
        "Describe only visible features; state uncertainty and image limitations. "
        "A qualified radiologist must review the image. Return only the requested "
        "JSON object matching the schema."
    )


def _provider_error_message(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except (AttributeError, TypeError, ValueError):
        return ""

    error = payload.get("error") if isinstance(payload, dict) else None
    message = error.get("message") if isinstance(error, dict) else None
    if not isinstance(message, str):
        return ""

    api_key = settings.GEMINI_API_KEY.strip()
    if api_key:
        message = message.replace(api_key, "[redacted]")
    return " ".join(message.split())[:400]


async def _request_gemini(image_data: str, mime_type: str, scan_type: str) -> VisualObservation:
    if not settings.GEMINI_API_KEY.strip():
        raise HTTPException(
            status_code=503,
            detail="Gemini visual observations are not configured. Set GEMINI_API_KEY in backend/.env.",
        )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent"
    )
    payload = {
        "contents": [{
            "parts": [
                {"text": _prompt_for(scan_type)},
                {"inline_data": {"mime_type": mime_type, "data": image_data}},
            ],
        }],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": OBSERVATION_SCHEMA,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=settings.GEMINI_TIMEOUT_SECONDS) as client:
            response = await client.post(
                url,
                headers={"x-goog-api-key": settings.GEMINI_API_KEY},
                json=payload,
            )
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="Gemini visual analysis timed out. Please retry.") from exc
    except httpx.RequestError as exc:
        logger.warning("Gemini request could not reach provider (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail="Could not reach the Gemini visual analysis service.") from exc

    if response.status_code in (400, 401, 403):
        logger.warning("Gemini rejected request with HTTP %s", response.status_code)
        provider_message = _provider_error_message(response)
        if response.status_code in (401, 403):
            reason = provider_message or "Check the backend API key and model access."
            detail = f"Gemini authentication or access failed (HTTP {response.status_code}): {reason}"
        else:
            reason = provider_message or "Check the image request format and configured model."
            detail = f"Gemini rejected the request (HTTP 400): {reason}"
        raise HTTPException(
            status_code=502,
            detail=detail,
        )
    if response.status_code == 429:
        provider_message = _provider_error_message(response)
        detail = "Gemini rate limit reached (HTTP 429)."
        if provider_message:
            detail = f"{detail} {provider_message}"
        raise HTTPException(status_code=503, detail=detail)
    if response.is_error:
        logger.warning("Gemini returned HTTP %s", response.status_code)
        provider_message = _provider_error_message(response)
        detail = f"Gemini visual analysis failed (HTTP {response.status_code})."
        if provider_message:
            detail = f"{detail} {provider_message}"
        raise HTTPException(status_code=502, detail=detail)

    try:
        response_data = response.json()
        text = response_data["candidates"][0]["content"]["parts"][0]["text"]
        observation = VisualObservation.model_validate_json(text)
    except (ValueError, KeyError, IndexError, TypeError, ValidationError) as exc:
        logger.warning("Gemini returned an invalid observation payload")
        raise HTTPException(status_code=502, detail="Gemini returned an invalid analysis response.") from exc
    return observation


async def analyze_visual_observation(
    image_bytes: bytes,
    scan_type: str,
    filename: str,
    user_id: str,
    access_token: str,
) -> dict:
    if scan_type not in {"chest_xray", "brain_mri"}:
        raise HTTPException(status_code=400, detail="scan_type must be chest_xray or brain_mri.")

    encoded, mime_type = _prepare_image(image_bytes)
    observation = await _request_gemini(encoded, mime_type, scan_type)
    record = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "scan_type": scan_type,
        "original_filename": filename,
        "provider": "Google Gemini",
        "model_name": settings.GEMINI_MODEL,
        "result": observation.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": VISION_DISCLAIMER,
    }
    try:
        with get_user_supabase(access_token) as supa:
            supa.table("image_observations").insert(record).execute()
        record["history_saved"] = True
        record["history_message"] = "Observation saved to your history."
    except Exception as exc:
        logger.warning("Visual observation generated but history save failed (%s)", type(exc).__name__)
        record["history_saved"] = False
        record["history_message"] = (
            "Observation generated, but could not be saved. Apply the image_observations "
            "schema and authenticated-user RLS grants, then verify Supabase settings."
        )
    return record


async def get_visual_observation_history(
    user_id: str,
    access_token: str,
    page: int = 1,
    limit: int = 10,
) -> dict:
    try:
        with get_user_supabase(access_token) as supa:
            result = (
                supa.table("image_observations")
                .select("*", count="exact")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .range((page - 1) * limit, page * limit - 1)
                .execute()
            )
    except Exception as exc:
        logger.exception("Failed to load visual observation history")
        raise HTTPException(
            status_code=503,
            detail=(
                "Observation history is unavailable. Check the Supabase schema "
                "and authenticated-user RLS grants."
            ),
        ) from exc
    return {"items": result.data, "total": result.count or 0, "page": page, "limit": limit}
