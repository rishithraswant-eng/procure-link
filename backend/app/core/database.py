import logging
from typing import Dict, Any, Optional
from supabase import create_client, Client
from app.config import settings

logger = logging.getLogger("procurelink.database")

_supabase_client: Optional[Client] = None

# In-memory store fallback for offline/demo development without Supabase connection
in_memory_db: Dict[str, Dict[str, Any]] = {
    "suppliers": {},
    "buyers": {},
    "contracts": {},
    "celery_task_log": {}
}

def get_supabase() -> Client:
    global _supabase_client
    if settings.DEMO_MODE:
        return None
    if _supabase_client is None:
        try:
            _supabase_client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
        except Exception as e:
            logger.warning(f"Could not connect to Supabase: {e}. Falling back to in-memory mode.")
            _supabase_client = None
    return _supabase_client
