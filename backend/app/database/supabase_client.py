# backend/app/database/supabase_client.py
from supabase import create_client, Client
from app.core.config import settings
import logging
from contextlib import contextmanager
from collections.abc import Iterator

logger = logging.getLogger(__name__)

_client: Client | None = None


def get_supabase() -> Client:
    """Return the privileged client for administrative operations only."""
    global _client
    if _client is None:
        if not settings.SUPABASE_URL or not settings.SUPABASE_SECRET_KEY:
            raise RuntimeError(
                "Supabase admin access is not configured. "
                "Set SUPABASE_URL and SUPABASE_SECRET_KEY in backend/.env."
            )
        _client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SECRET_KEY)
    return _client


@contextmanager
def get_user_supabase(access_token: str) -> Iterator[Client]:
    """Create a user-scoped client so Postgres RLS enforces ownership."""
    if not settings.SUPABASE_URL or not settings.SUPABASE_PUBLISHABLE_KEY:
        raise RuntimeError(
            "Supabase user access is not configured. "
            "Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in backend/.env."
        )
    if not access_token:
        raise RuntimeError("A valid Supabase user access token is required for database access.")

    client = create_client(settings.SUPABASE_URL, settings.SUPABASE_PUBLISHABLE_KEY)
    client.postgrest.auth(access_token)
    try:
        yield client
    finally:
        client.postgrest.session.close()
