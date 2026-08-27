import logging
from typing import Dict, Any
from app.core.database import get_supabase, in_memory_db

logger = logging.getLogger("procurelink.realtime")

def publish_status_update(contract_id: str, status: str, step_details: Dict[str, Any] = None):
    """
    Publishes extraction status updates.
    Writes to Supabase DB (triggers Realtime subscription on frontend).
    Direct Realtime broadcast not used — frontend subscribes to DB table changes.
    """
    logger.info(f"[STATUS] contract:{contract_id} -> {status} | {step_details}")

    # Update memory store
    if contract_id in in_memory_db["contracts"]:
        in_memory_db["contracts"][contract_id]["extraction_status"] = status

    # Update Supabase DB — frontend Realtime subscription picks this up automatically
    client = get_supabase()
    if client:
        try:
            update_payload = {"extraction_status": status}
            if step_details:
                update_payload.update(step_details)
            client.table("contracts").update(update_payload).eq("id", contract_id).execute()
        except Exception as e:
            logger.warning(f"Supabase status update failed: {e}")
