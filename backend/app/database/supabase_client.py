# backend/app/database/supabase_client.py
from supabase import create_client, Client
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

_client: Client | None = None

def get_supabase() -> Client:
    global _client
    if _client is None:
        if not settings.SUPABASE_URL or not settings.SUPABASE_SECRET_KEY:
            logger.warning("Supabase credentials not configured. Database operations will fail.")
            raise RuntimeError("Supabase not configured. Set SUPABASE_URL and SUPABASE_SECRET_KEY in .env")
        _client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SECRET_KEY)
    return _client
