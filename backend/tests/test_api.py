"""
backend/tests/test_api.py
Tests for FastAPI endpoints — authentication, upload, models, history.
"""
import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# ── Mock Supabase before import ───────────────────────────────────────────────
import unittest.mock as mock

with mock.patch.dict("os.environ", {
    "DEBUG": "false",
    "SUPABASE_URL": "https://mock.supabase.co",
    "SUPABASE_SERVICE_KEY": "mock-key",
    "SUPABASE_JWT_SECRET": "mock-secret-32-chars-xxxxxxxxxx",
}):
    from app.main import app

client = TestClient(app, raise_server_exceptions=False)


# ── Health ────────────────────────────────────────────────────────────────────
def test_health_ok():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "torch_version" in data
    assert "cuda_available" in data
    assert isinstance(data["models_loaded"], int)


def test_health_contains_version():
    resp = client.get("/api/health")
    assert resp.json()["version"] == "1.0.0"


# ── Authentication guard ──────────────────────────────────────────────────────
def test_analyze_requires_auth():
    resp = client.post("/api/analyze")
    assert resp.status_code in (401, 403, 422)


def test_history_requires_auth():
    resp = client.get("/api/history")
    assert resp.status_code in (401, 403)


def test_models_requires_auth():
    resp = client.get("/api/models")
    assert resp.status_code in (401, 403)


def test_compare_requires_auth():
    resp = client.get("/api/models/compare")
    assert resp.status_code in (401, 403)


def test_dashboard_stats_requires_auth():
    resp = client.get("/api/dashboard/stats")
    assert resp.status_code in (401, 403)


def test_dataset_info_requires_auth():
    resp = client.get("/api/dataset/info")
    assert resp.status_code in (401, 403)


# ── Invalid file upload ───────────────────────────────────────────────────────
def test_analyze_invalid_file_type():
    """Should reject non-image files."""
    # Even without auth, 401 is expected before reaching file validation
    files = {"file": ("test.pdf", b"%PDF-1.4", "application/pdf")}
    resp = client.post("/api/analyze", files=files, data={"model_name": "ResNet50"})
    assert resp.status_code in (400, 401, 403, 422)


def test_analyze_missing_file():
    """Should return 422 when no file is provided."""
    resp = client.post("/api/analyze", data={"model_name": "ResNet50"})
    assert resp.status_code in (401, 422)


# ── Unknown routes ────────────────────────────────────────────────────────────
def test_404_for_unknown_route():
    resp = client.get("/api/nonexistent")
    assert resp.status_code == 404


# ── Report endpoint ───────────────────────────────────────────────────────────
def test_report_requires_auth():
    resp = client.post("/api/reports/generate", json={"analysis_id": "fake-id"})
    assert resp.status_code in (401, 403)
