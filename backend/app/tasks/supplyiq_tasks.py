from app.core.cel_app import celery_app
from app.agent.supplyiq import run_agent
from supabase import create_client
from app.config import settings

client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)

@celery_app.task(name="tasks.run_supplyiq_agent")
def run_supplyiq_agent_task(order_id: str, mode: str = "REACTIVE"):
    """
    Executes the SupplyIQ LangGraph agent for a given order ID.
    Modes: REACTIVE (triggered by user), PROACTIVE (triggered by system/LNN).
    """
    # Log task start if needed
    run_agent(order_id)
    return f"Agent finished for order {order_id}"

@celery_app.task(name="tasks.proactive_supplyiq_scan")
def proactive_supplyiq_scan_task(commodity_id: str = None):
    """
    Scans all open orders linked to a commodity that is in CLAIM_NOW state,
    and runs the agent proactively.
    """
    if not commodity_id:
        return "No commodity provided."
    
    # In a real scenario, we would map commodity to SKUs, and then find pending orders.
    # For now, let's just trigger for all PENDING orders.
    resp = client.table('orders').select('id').eq('status', 'PENDING').execute()
    for row in resp.data:
        run_supplyiq_agent_task.delay(row['id'], mode="PROACTIVE")
        
    return f"Proactive scan triggered for {len(resp.data)} orders."
