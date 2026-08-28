import logging
from datetime import datetime, date, timedelta
from app.core.cel_app import celery_app
from app.core.database import get_supabase
from app.services.commodity_monitor import get_latest_price, evaluate_breach, calculate_entitlement
from app.tasks.supplyiq_tasks import proactive_supplyiq_scan_task

logger = logging.getLogger("procurelink.tasks.monitoring")

@celery_app.task(name="app.tasks.monitoring_tasks.evaluate_thresholds")
def evaluate_thresholds():
    """
    Evaluates all active contracts against current commodity prices.
    Creates or updates breach events and calculates accumulated entitlement.
    """
    client = get_supabase()
    if not client:
        return {"status": "error", "message": "Supabase client not initialized"}

    # Fetch all contracts with active monitoring
    contracts_res = client.table("contracts").select("*").eq("monitoring_active", True).execute()
    contracts = contracts_res.data or []

    for contract in contracts:
        contract_id = contract["id"]
        commodity = contract.get("commodity_index", "MCX_STEEL_HRC")
        current_price = get_latest_price(commodity)
        if current_price is None:
            continue

        eval_result = evaluate_breach(contract, current_price)
        
        # Check if there's an ACTIVE breach event
        breach_res = client.table("breach_events").select("*").eq("contract_id", contract_id).eq("status", "ACTIVE").order("created_at", desc=True).limit(1).execute()
        active_breach = breach_res.data[0] if breach_res.data else None

        if eval_result["breach_active"]:
            if not active_breach:
                # Create a new breach event
                breach_start_date = date.today()
                notice_deadline = breach_start_date + timedelta(days=int(contract.get("notice_period_days") or 14))
                
                new_breach = {
                    "contract_id": contract_id,
                    "supplier_id": contract["supplier_id"],
                    "commodity": commodity,
                    "breach_start_date": str(breach_start_date),
                    "baseline_price": eval_result["baseline_price"],
                    "threshold_price": eval_result["threshold_price"],
                    "peak_price": current_price,
                    "latest_price": current_price,
                    "accumulated_entitlement_inr": 0.0,
                    "days_above_threshold": 1,
                    "claim_window_recommendation": eval_result["claim_window_recommendation"],
                    "lnn_sustained_prob_30d": eval_result["lnn_sustained_prob_30d"],
                    "notice_deadline": str(notice_deadline),
                    "notice_days_remaining": int(contract.get("notice_period_days") or 14),
                    "status": "ACTIVE"
                }
                
                # Calculate entitlement
                entitlement = calculate_entitlement(contract, new_breach, current_price)
                new_breach["accumulated_entitlement_inr"] = entitlement
                
                client.table("breach_events").insert(new_breach).execute()
                
                if eval_result["claim_window_recommendation"] == "CLAIM_NOW":
                    proactive_supplyiq_scan_task.delay(commodity)
            else:
                # Update existing breach event
                days_breached = (date.today() - date.fromisoformat(active_breach["breach_start_date"])).days + 1
                active_breach["days_above_threshold"] = days_breached
                active_breach["latest_price"] = current_price
                if current_price > float(active_breach.get("peak_price") or 0):
                    active_breach["peak_price"] = current_price
                    
                active_breach["claim_window_recommendation"] = eval_result["claim_window_recommendation"]
                active_breach["lnn_sustained_prob_30d"] = eval_result["lnn_sustained_prob_30d"]
                
                # Update notice days remaining
                if active_breach.get("notice_deadline"):
                    nd = date.fromisoformat(active_breach["notice_deadline"])
                    active_breach["notice_days_remaining"] = (nd - date.today()).days
                
                entitlement = calculate_entitlement(contract, active_breach, current_price)
                active_breach["accumulated_entitlement_inr"] = entitlement
                
                client.table("breach_events").update({
                    "days_above_threshold": days_breached,
                    "latest_price": current_price,
                    "peak_price": active_breach["peak_price"],
                    "claim_window_recommendation": active_breach["claim_window_recommendation"],
                    "lnn_sustained_prob_30d": active_breach["lnn_sustained_prob_30d"],
                    "notice_days_remaining": active_breach.get("notice_days_remaining"),
                    "accumulated_entitlement_inr": entitlement,
                    "last_evaluated_at": datetime.utcnow().isoformat()
                }).eq("id", active_breach["id"]).execute()
                
                if eval_result["claim_window_recommendation"] == "CLAIM_NOW" and active_breach["claim_window_recommendation"] != "CLAIM_NOW":
                    proactive_supplyiq_scan_task.delay(commodity)
        else:
            if active_breach:
                # Close the breach event
                client.table("breach_events").update({
                    "status": "RESOLVED",
                    "breach_end_date": str(date.today()),
                    "last_evaluated_at": datetime.utcnow().isoformat()
                }).eq("id", active_breach["id"]).execute()
                
    return {"status": "SUCCESS"}
