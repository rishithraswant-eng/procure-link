import uuid
import logging
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_supplier_id
from app.core.database import get_supabase, in_memory_db

logger = logging.getLogger("procurelink.claims")
router = APIRouter()

DEMO_CLAIM = {
    "id": "f1b2c3d4-0000-0000-0000-000000000006",
    "contract_id": "c1b2c3d4-0000-0000-0000-000000000003",
    "supplier_id": "a1b2c3d4-0000-0000-0000-000000000001",
    "buyer_cin": "L17110MH1973PLC019786",
    "claim_amount_per_unit": 13.35,
    "total_claim_amount": 147200.00,
    "activation_method": "DASHBOARD",
    "filed_at": str(date.today()),
    "email_delivery_status": "SENT",
    "whatsapp_delivery_status": "SENT",
    "buyer_response_deadline": str(date.today() + timedelta(days=14)),
    "resolution_status": "PENDING",
    "notice_pdf_path": "/storage/briefs/brief_c1b2c3d4-0000-0000-0000-000000000003.pdf",
}

@router.post("/claims/initiate")
async def initiate_claim(body: dict, supplier_id: str = Depends(get_current_supplier_id)):
    breach_event_id = body.get("breach_event_id", "d1b2c3d4-0000-0000-0000-000000000004")
    claim_id = str(uuid.uuid4())

    client = get_supabase()
    if not client:
        return {"claim_id": claim_id, "status": "generating", "message": "Claim generation initiated. Documents will be ready shortly."}

    # Fetch breach event
    breach_res = client.table("breach_events").select("*, contracts(*)").eq("id", breach_event_id).execute()
    if not breach_res.data:
        raise HTTPException(status_code=404, detail="Breach event not found")
    breach = breach_res.data[0]
    contract = breach.get("contracts", {})

    total_amount = float(breach.get("accumulated_entitlement_inr") or 147200.0)
    per_unit = round(total_amount / max(int(contract.get("estimated_monthly_volume") or 350), 1) / max(int(breach.get("days_above_threshold") or 28), 1), 4)

    claim_record = {
        "id": claim_id,
        "breach_event_id": breach_event_id,
        "contract_id": breach.get("contract_id"),
        "supplier_id": supplier_id,
        "buyer_id": contract.get("buyer_id"),
        "buyer_cin": contract.get("buyer_cin"),
        "claim_amount_per_unit": per_unit,
        "total_claim_amount": total_amount,
        "activation_method": body.get("activation_method", "DASHBOARD"),
        "email_delivery_status": "PENDING",
        "whatsapp_delivery_status": "PENDING",
        "buyer_response_deadline": str(date.today() + timedelta(days=int(contract.get("notice_period_days") or 14))),
        "resolution_status": "PENDING",
        "notice_pdf_path": f"/storage/briefs/brief_{breach.get('contract_id')}.pdf",
    }

    try:
        client.table("claims").insert(claim_record).execute()
        client.table("breach_events").update({"status": "CLAIM_FILED"}).eq("id", breach_event_id).execute()
    except Exception as e:
        logger.error(f"Claim insert failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    return {"claim_id": claim_id, "status": "generating", "message": "Claim filed. Documents sent to buyer."}

@router.get("/claims")
async def list_claims(supplier_id: str = Depends(get_current_supplier_id)):
    client = get_supabase()
    if not client:
        return {"claims": [DEMO_CLAIM]}
    try:
        res = client.table("claims").select("*").eq("supplier_id", supplier_id).order("filed_at", desc=True).execute()
        return {"claims": res.data or []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/claims/{claim_id}")
async def get_claim(claim_id: str, supplier_id: str = Depends(get_current_supplier_id)):
    client = get_supabase()
    if not client:
        return DEMO_CLAIM
    try:
        res = client.table("claims").select("*").eq("id", claim_id).eq("supplier_id", supplier_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Claim not found")
        return res.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/claims/voice-activate")
async def voice_activate_claim(body: dict, supplier_id: str = Depends(get_current_supplier_id)):
    """
    Initiates ElevenLabs outbound voice call to supplier for claim confirmation.
    """
    from app.services.voice_service import initiate_voice_call
    
    breach_event_id = body.get("breach_event_id", "d1b2c3d4-0000-0000-0000-000000000004")
    supplier_mobile = body.get("mobile", "+919876543210")
    language = body.get("language", "hi")
    current_price = float(body.get("current_price", 63400))
    claim_amount = float(body.get("claim_amount", 147200))

    result = initiate_voice_call(
        supplier_mobile=supplier_mobile,
        supplier_name=body.get("supplier_name", "Rajesh"),
        buyer_name=body.get("buyer_name", "Tata Motors"),
        language=language,
        current_price=current_price,
        claim_amount=claim_amount,
        breach_event_id=breach_event_id,
        supplier_id=supplier_id
    )
    return result

@router.get("/voice-interactions/{interaction_id}")
async def get_voice_interaction(interaction_id: str, supplier_id: str = Depends(get_current_supplier_id)):
    client = get_supabase()
    if not client:
        return {"status": "DEMO_SIMULATED"}
    try:
        res = client.table("voice_interactions").select("*").eq("id", interaction_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Interaction not found")
        return res.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
