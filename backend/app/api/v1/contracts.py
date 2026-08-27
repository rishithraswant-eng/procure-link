import os
import uuid
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, File, UploadFile, Form, HTTPException, status
from app.schemas.contract import ContractUploadResponse
from app.core.auth import get_current_user
from app.core.database import get_supabase, in_memory_db
from app.tasks.contract_tasks import process_contract_task

logger = logging.getLogger("procurelink.contracts_api")

router = APIRouter()

# Default demo supplier
DEMO_SUPPLIER_ID = "a1b2c3d4-0000-0000-0000-000000000001"

@router.post("/contracts/upload", response_model=ContractUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_contract(
    file: UploadFile = File(...),
    buyer_company_name: str = Form("Tata Motors Limited"),
    buyer_cin: Optional[str] = Form("L28920MH1945PLC004520"),
    contract_ref_number: Optional[str] = Form("CON-2026-9842"),
    estimated_monthly_volume: Optional[int] = Form(500),
    supplier_id: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    """
    POST /api/v1/contracts/upload
    Accepts PDF contract upload, saves file, enqueues background extraction pipeline.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF supply contract documents are supported.")
        
    contract_id = str(uuid.uuid4())
    active_supplier_id = supplier_id or DEMO_SUPPLIER_ID
    
    # Read PDF content
    pdf_bytes = await file.read()
    
    # Save file to local storage directory
    storage_dir = os.path.join("storage", "contracts")
    os.makedirs(storage_dir, exist_ok=True)
    pdf_path = os.path.join(storage_dir, f"{contract_id}.pdf")
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)
        
    # Save contract metadata in DB / Memory store
    contract_record = {
        "id": contract_id,
        "supplier_id": active_supplier_id,
        "buyer_company_name": buyer_company_name,
        "buyer_cin": buyer_cin,
        "contract_ref_number": contract_ref_number,
        "raw_pdf_path": pdf_path,
        "contract_type": "draft",
        "extraction_status": "PENDING",
        "extraction_started_at": datetime.utcnow().isoformat(),
        "estimated_monthly_volume": estimated_monthly_volume,
        "unit_of_measure": "MT",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    in_memory_db["contracts"][contract_id] = contract_record
    
    client = get_supabase()
    if client:
        try:
            client.table("contracts").insert(contract_record).execute()
        except Exception as e:
            logger.warning(f"Could not write contract row to Supabase: {e}")

    # Convert PDF bytes to hex string for task payload
    pdf_hex = pdf_bytes.hex()
    
    # Run synchronously in a thread for local test
    import threading
    threading.Thread(target=process_contract_task, args=(contract_id, pdf_hex)).start()

    return ContractUploadResponse(
        contract_id=contract_id,
        supplier_id=active_supplier_id,
        buyer_company_name=buyer_company_name,
        status="PENDING",
        message="Contract uploaded successfully. Processing pipeline initiated."
    )

@router.get("/contracts/{contract_id}")
async def get_contract_analysis(contract_id: str, current_user: dict = Depends(get_current_user)):
    """
    GET /api/v1/contracts/:id
    Returns complete contract analysis state, PVC formula, weighted fairness breakdown, and brief PDF path.
    """
    contract = in_memory_db["contracts"].get(contract_id)
    
    client = get_supabase()
    if client and not contract:
        try:
            res = client.table("contracts").select("*").eq("id", contract_id).execute()
            if res.data:
                contract = res.data[0]
        except Exception as db_err:
            logger.warning(f"Supabase fetch failed: {db_err}")
            
    if not contract:
        raise HTTPException(status_code=404, detail=f"Contract {contract_id} not found.")

    return contract

@router.get("/contracts/{contract_id}/analysis")
async def get_contract_analysis_detail(contract_id: str, current_user: dict = Depends(get_current_user)):
    """Returns extracted PVC params, fairness score, breakdown, and brief PDF path."""
    contract = in_memory_db["contracts"].get(contract_id)
    client = get_supabase()
    if client and not contract:
        try:
            res = client.table("contracts").select("*").eq("id", contract_id).execute()
            if res.data:
                contract = res.data[0]
        except Exception as e:
            logger.warning(f"DB fetch failed: {e}")
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    return {
        "contract_id": contract_id,
        "pvc_clause_present": contract.get("pvc_clause_present"),
        "pvc_clause_type": contract.get("pvc_clause_type"),
        "pvc_formula_json": contract.get("pvc_formula_json"),
        "commodity_index": contract.get("commodity_index"),
        "baseline_price": contract.get("baseline_price"),
        "threshold_pct": contract.get("threshold_pct"),
        "fairness_score_total": contract.get("fairness_score_total"),
        "fairness_breakdown": contract.get("fairness_breakdown"),
        "extraction_status": contract.get("extraction_status"),
        "extraction_confidence": contract.get("extraction_confidence"),
        "negotiation_brief_pdf_path": contract.get("negotiation_brief_pdf_path"),
        "monitoring_active": contract.get("monitoring_active"),
    }

@router.get("/contracts")
async def list_contracts(current_user: dict = Depends(get_current_user)):
    """Lists all contracts for the current supplier."""
    client = get_supabase()
    supplier_id = DEMO_SUPPLIER_ID
    if client:
        try:
            res = client.table("contracts").select(
                "id, buyer_company_name, commodity_index, fairness_score_total, monitoring_active, extraction_status, created_at, pvc_clause_type"
            ).eq("supplier_id", supplier_id).is_("deleted_at", "null").order("created_at", desc=True).execute()
            return {"contracts": res.data or []}
        except Exception as e:
            logger.warning(f"list_contracts DB error: {e}")
    return {"contracts": list(in_memory_db["contracts"].values())}
