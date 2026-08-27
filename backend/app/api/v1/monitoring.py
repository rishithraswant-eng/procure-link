from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_supplier_id
from app.core.database import get_supabase
from app.services.commodity_monitor import (
    get_latest_price, get_price_history, evaluate_breach, calculate_entitlement
)

router = APIRouter()

@router.get("/monitoring/{contract_id}/live")
async def get_live_monitoring(contract_id: str, supplier_id: str = Depends(get_current_supplier_id)):
    client = get_supabase()
    if not client:
        # Return demo data
        return {
            "contract_id": contract_id,
            "commodity": "MCX_STEEL_HRC",
            "current_price": 63400.00,
            "threshold_price": 58042.50,
            "baseline_price": 54500.00,
            "breach_active": True,
            "days_breached": 28,
            "accumulated_entitlement_inr": 147200.00,
            "claim_window_recommendation": "CLAIM_NOW",
            "lnn_sustained_prob": 0.71,
            "notice_deadline": "2026-08-29",
            "days_to_notice_expiry": 2,
            "lnn_forecast": {
                "p10_30d": 61200.00, "p50_30d": 64800.00, "p90_30d": 68200.00,
                "generated_at": "2026-08-27T00:00:00Z"
            }
        }

    # Real path
    contract_res = client.table("contracts").select("*").eq("id", contract_id).eq("supplier_id", supplier_id).execute()
    if not contract_res.data:
        raise HTTPException(status_code=404, detail="Contract not found")
    contract = contract_res.data[0]

    breach_res = client.table("breach_events").select("*").eq("contract_id", contract_id).eq("status", "ACTIVE").order("created_at", desc=True).limit(1).execute()
    breach = breach_res.data[0] if breach_res.data else {}

    commodity = contract.get("commodity_index", "MCX_STEEL_HRC")
    current_price = get_latest_price(commodity) or 63400.00
    eval_result = evaluate_breach(contract, current_price)

    entitlement = calculate_entitlement(contract, breach, current_price) if breach else 0.0

    from app.services.commodity_monitor import get_latest_lnn_forecast
    forecast = get_latest_lnn_forecast(commodity) or {}

    notice_deadline = breach.get("notice_deadline")
    days_to_expiry = None
    if notice_deadline:
        from datetime import date
        nd = date.fromisoformat(str(notice_deadline))
        days_to_expiry = (nd - date.today()).days

    return {
        "contract_id": contract_id,
        "commodity": commodity,
        "current_price": current_price,
        "threshold_price": eval_result["threshold_price"],
        "baseline_price": eval_result["baseline_price"],
        "breach_active": eval_result["breach_active"],
        "days_breached": breach.get("days_above_threshold", 0),
        "accumulated_entitlement_inr": entitlement,
        "claim_window_recommendation": eval_result["claim_window_recommendation"],
        "lnn_sustained_prob": eval_result["lnn_sustained_prob_30d"],
        "notice_deadline": notice_deadline,
        "days_to_notice_expiry": days_to_expiry,
        "lnn_forecast": {
            "p10_30d": forecast.get("horizon_30d_p10"),
            "p50_30d": forecast.get("horizon_30d_p50"),
            "p90_30d": forecast.get("horizon_30d_p90"),
            "generated_at": str(forecast.get("forecast_generated_at", ""))
        }
    }

@router.get("/monitoring/dashboard")
async def get_dashboard_summary(supplier_id: str = Depends(get_current_supplier_id)):
    client = get_supabase()
    if not client:
        return {
            "total_entitlement_inr": 147200.00,
            "active_breaches": [{"contract_id": "c1b2c3d4-0000-0000-0000-000000000003", "commodity": "MCX_STEEL_HRC", "entitlement": 147200.00, "recommendation": "CLAIM_NOW"}],
            "urgent_notices": [{"contract_id": "c1b2c3d4-0000-0000-0000-000000000003", "days_remaining": 2}]
        }
    breaches = client.table("breach_events").select("*, contracts(commodity_index, baseline_price, threshold_pct, estimated_monthly_volume, pvc_formula_json)").eq("supplier_id", supplier_id).eq("status", "ACTIVE").execute()
    total = sum(float(b.get("accumulated_entitlement_inr") or 0) for b in (breaches.data or []))
    urgent = [{"contract_id": b["contract_id"], "days_remaining": b.get("notice_days_remaining")} for b in (breaches.data or []) if (b.get("notice_days_remaining") or 99) <= 7]
    return {
        "total_entitlement_inr": total,
        "active_breaches": [{"contract_id": b["contract_id"], "commodity": b["commodity"], "entitlement": float(b.get("accumulated_entitlement_inr") or 0), "recommendation": b.get("claim_window_recommendation")} for b in (breaches.data or [])],
        "urgent_notices": urgent
    }

@router.get("/commodity/{commodity}/price-history")
async def get_price_history_endpoint(commodity: str, days: int = 90, supplier_id: str = Depends(get_current_supplier_id)):
    data = get_price_history(commodity, days)
    return {"commodity": commodity, "days": days, "data": data}
