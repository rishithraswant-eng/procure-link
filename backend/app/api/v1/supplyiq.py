from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
from app.core.database import get_supabase
from app.tasks.supplyiq_tasks import run_supplyiq_agent_task
from app.services.voice_service import initiate_order_approval_call

router = APIRouter(prefix="/supplyiq", tags=["SupplyIQ"])

@router.get("/orders")
def get_orders():
    client = get_supabase()
    res = client.table("orders").select("*, customers(name, tier), suppliers(company_name)").order("created_at", desc=True).execute()
    return res.data

@router.post("/orders/{order_id}/trigger")
def trigger_agent(order_id: str):
    client = get_supabase()
    # verify order
    res = client.table("orders").select("id").eq("id", order_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Trigger celery task
    run_supplyiq_agent_task.delay(order_id, mode="REACTIVE")
    return {"status": "success", "message": "Agent triggered", "order_id": order_id}

@router.get("/orders/{order_id}/reasoning")
def get_reasoning_logs(order_id: str):
    client = get_supabase()
    res = client.table("agent_reasoning_log").select("*").eq("order_id", order_id).order("step_number", desc=False).execute()
    return res.data

@router.get("/orders/{order_id}/plans")
def get_fulfilment_plans(order_id: str):
    client = get_supabase()
    res = client.table("fulfilment_plans").select("*").eq("order_id", order_id).order("rank", desc=False).execute()
    return res.data

@router.post("/plans/{plan_id}/approve")
def approve_plan(plan_id: str):
    client = get_supabase()
    plan_res = client.table("fulfilment_plans").select("*").eq("id", plan_id).single().execute()
    if not plan_res.data:
        raise HTTPException(status_code=404, detail="Plan not found")
        
    client.table("fulfilment_plans").update({"status": "APPROVED"}).eq("id", plan_id).execute()
    client.table("orders").update({"status": "EXECUTING"}).eq("id", plan_res.data["order_id"]).execute()
    
    return {"status": "success", "message": "Plan approved"}

@router.post("/plans/{plan_id}/voice-call")
def trigger_voice_approval(plan_id: str, supplier_mobile: str, language: str = 'en'):
    client = get_supabase()
    plan_res = client.table("fulfilment_plans").select("*, orders(sku)").eq("id", plan_id).single().execute()
    if not plan_res.data:
        raise HTTPException(status_code=404, detail="Plan not found")
        
    plan = plan_res.data
    order = plan.get("orders")
    sku = order.get("sku") if order else "Unknown Part"
    cost = plan.get("total_cost_inr", 0)
    lead_time = plan.get("total_lead_time_days", 0)
    order_id = plan.get("order_id")
    
    result = initiate_order_approval_call(
        supplier_mobile=supplier_mobile,
        language=language,
        order_id=order_id,
        plan_id=plan_id,
        sku=sku,
        cost=cost,
        lead_time=lead_time
    )
    
    return result
