"""
db/client.py

Two Supabase clients with different permission levels:

  get_client()
    Uses the anon key. Respects Row Level Security.
    Use for user-facing web routes after the user has authenticated.

  get_service_client()
    Uses the service role key. Bypasses RLS entirely.
    Use ONLY in backend workers, seed scripts, and admin tasks.
    NEVER expose this client to browser-facing code.
"""

from supabase import create_client, Client
from config.settings import settings


def get_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)


def get_service_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)