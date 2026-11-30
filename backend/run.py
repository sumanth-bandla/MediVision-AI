#!/usr/bin/env python3
"""
backend/run.py
Quick start script for the MediVision AI backend.

Usage:
    python run.py              # development (reload enabled)
    python run.py --prod       # production (no reload)
"""
import sys
import uvicorn

if __name__ == "__main__":
    is_prod = "--prod" in sys.argv
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=not is_prod,
        log_level="info",
        workers=1,  # Use 1 worker so model registry stays in memory
    )
