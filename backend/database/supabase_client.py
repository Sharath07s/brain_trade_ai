"""
Supabase client — single module that initialises and exposes the client.

Environment variables required:
  SUPABASE_URL        – project URL (https://<ref>.supabase.co)
  SUPABASE_KEY        – anon/public key (safe for server-side queries)
  SUPABASE_SECRET_KEY – service-role key (NEVER sent to the browser)

The service-role client bypasses Row Level Security and should be used ONLY
in trusted backend code.  The anon client respects RLS policies.
"""

import os
import logging
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
SUPABASE_SECRET_KEY: str = os.getenv("SUPABASE_SECRET_KEY", "")

# ---------------------------------------------------------------------------
# Public (anon) client – subject to RLS
# ---------------------------------------------------------------------------
_anon_client: Client | None = None

if SUPABASE_URL and SUPABASE_KEY:
    try:
        _anon_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        logger.info("✅ Supabase anon client initialised")
    except Exception as exc:
        logger.error("❌ Failed to initialise Supabase anon client: %s", exc)
else:
    logger.warning("⚠️  SUPABASE_URL or SUPABASE_KEY not set – anon client unavailable")

# ---------------------------------------------------------------------------
# Service-role client – bypasses RLS (backend-only, never expose to frontend)
# ---------------------------------------------------------------------------
_service_client: Client | None = None

if SUPABASE_URL and SUPABASE_SECRET_KEY:
    try:
        _service_client = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)
        logger.info("✅ Supabase service-role client initialised")
    except Exception as exc:
        logger.error("❌ Failed to initialise Supabase service-role client: %s", exc)
else:
    logger.warning("⚠️  SUPABASE_SECRET_KEY not set – service client unavailable, falling back to anon")
    _service_client = _anon_client  # graceful fallback


def get_supabase() -> Client | None:
    """Return the anon client (respects RLS)."""
    return _anon_client


def get_service_client() -> Client | None:
    """Return the service-role client (bypasses RLS). Backend use only."""
    return _service_client


def is_connected() -> bool:
    """Quick health check – returns True if at least one client is available."""
    return _anon_client is not None or _service_client is not None
