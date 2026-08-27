from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_supplier_id
from app.core.database import get_supabase

router = APIRouter()

DEMO_BUYER = {
    "buyer_cin": "L17110MH1973PLC019786",
    "buyer_name": "Tata Motors Limited",
    "honor_rate": 0.8235,
    "total_claims": 34,
    "claims_honored": 28,
    "claims_disputed": 4,
    "claims_timed_out": 2,
    "avg_resolution_days": 19.0,
    "honor_rate_trend": "STABLE",
    "data_sufficient": True
}

@router.get("/buyers/{cin}/accountability")
async def get_buyer_accountability(cin: str, supplier_id: str = Depends(get_current_supplier_id)):
    client = get_supabase()
    if not client:
        return DEMO_BUYER
    try:
        res = client.table("buyer_accountability").select("*").eq("buyer_cin", cin).eq("is_publicly_visible", True).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Buyer not found or insufficient data")
        row = res.data[0]
        return {
            "buyer_cin": row["buyer_cin"],
            "buyer_name": row["buyer_name"],
            "honor_rate": float(row.get("honor_rate") or 0),
            "total_claims": row.get("total_valid_claims", 0),
            "claims_honored": row.get("claims_honored", 0),
            "claims_disputed": row.get("claims_disputed", 0),
            "claims_timed_out": row.get("claims_timed_out", 0),
            "avg_resolution_days": float(row.get("avg_resolution_days") or 0),
            "data_sufficient": row.get("data_sufficient", False)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/buyers/search")
async def search_buyers(q: str, supplier_id: str = Depends(get_current_supplier_id)):
    client = get_supabase()
    if not client:
        return [DEMO_BUYER]
    try:
        res = client.table("buyer_accountability").select("buyer_cin, buyer_name, honor_rate, data_sufficient").ilike("buyer_name", f"%{q}%").eq("is_publicly_visible", True).execute()
        return res.data or []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
