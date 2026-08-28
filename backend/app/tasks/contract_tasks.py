import os
import time
import uuid
import logging
from datetime import datetime
from app.core.cel_app import celery_app
from app.core.database import get_supabase, in_memory_db
from app.services.extractor import extract_text_from_pdf
from app.services.anonymizer import anonymize_contract_text
from app.services.gemini_chain import execute_gemini_3_call_chain
from app.services.pvc_classifier import classify_pvc_template
from app.services.fairness_scorer import calculate_fairness_score
from app.services.brief_generator import generate_negotiation_brief_pdf
from app.services.realtime import publish_status_update

logger = logging.getLogger("procurelink.tasks")

def write_task_log(task_id: str, reference_id: str, status: str, error_msg: str = None, duration_ms: int = None, started_at: datetime = None):
    """Inserts or updates task execution log in celery_task_log table and memory store."""
    log_entry = {
        "id": str(uuid.uuid4()),
        "task_name": "process_contract_task",
        "celery_task_id": task_id,
        "reference_id": reference_id,
        "reference_type": "contract",
        "status": status,
        "error_message": error_msg,
        "started_at": started_at.isoformat() if started_at else None,
        "completed_at": datetime.utcnow().isoformat() if status in ["SUCCESS", "FAILURE"] else None,
        "duration_ms": duration_ms
    }
    in_memory_db["celery_task_log"][task_id] = log_entry
    
    client = get_supabase()
    if client:
        try:
            client.table("celery_task_log").upsert(log_entry, on_conflict="celery_task_id").execute()
        except Exception as e:
            logger.warning(f"Could not write to celery_task_log DB: {e}")

@celery_app.task(bind=True, name="app.tasks.contract_tasks.process_contract_task")
def process_contract_task(self, contract_id: str, pdf_bytes_hex: str = None):
    """
    Celery background task for full contract intelligence extraction pipeline:
    1. Extract text (PyMuPDF -> Tesseract OCR fallback)
    2. Anonymize PII
    3. Gemini 3-Call prompt chain
    4. PVC template classifier & weighted fairness scoring (/25)
    5. WeasyPrint Negotiation Brief PDF generation
    6. Audit log to celery_task_log
    """
    start_time = time.time()
    task_id = self.request.id or str(uuid.uuid4())
    started_at = datetime.utcnow()
    
    # 1. Log RUNNING status
    write_task_log(task_id=task_id, reference_id=contract_id, status="RUNNING", started_at=started_at)
    publish_status_update(contract_id, "PROCESSING", {"step": "1/4", "message": "Reading PDF Document"})

    try:
        # Fetch contract details
        contract = in_memory_db["contracts"].get(contract_id, {})
        client = get_supabase()
        if client and not contract:
            res = client.table("contracts").select("*").eq("id", contract_id).execute()
            if res.data:
                contract = res.data[0]

        # Retrieve PDF bytes
        pdf_bytes = bytes.fromhex(pdf_bytes_hex) if pdf_bytes_hex else b"%PDF-1.4 Mock Contract Content..."
        
        # 2. Extract Text
        publish_status_update(contract_id, "PROCESSING", {"step": "2/4", "message": "Extracting Layout & Text"})
        extract_result = extract_text_from_pdf(pdf_bytes)
        if not extract_result or len(extract_result) < 3:
            raw_text, extract_method, quality_score = "", "fallback", 0.0
        else:
            raw_text, extract_method, quality_score = extract_result
        
        # 3. Anonymize Text
        anon_text = anonymize_contract_text(
            raw_text,
            supplier_name=contract.get("supplier_name", "Supplier"),
            buyer_name=contract.get("buyer_company_name", "Buyer Entity")
        )
        
        # 4. Gemini 3-Call Chain
        publish_status_update(contract_id, "PROCESSING", {"step": "3/4", "message": "Running Gemini 2.0 Flash Intelligence Chain"})
        pvc_schema, val_schema = execute_gemini_3_call_chain(anon_text)
        
        # 5. Template Classification & Fairness Scoring
        pvc_dict = pvc_schema.model_dump()
        template_code = classify_pvc_template(pvc_dict)
        pvc_schema.pvc_clause_type = template_code
        
        total_score, breakdown = calculate_fairness_score(pvc_schema)
        
        # 6. Generate Negotiation Brief PDF
        publish_status_update(contract_id, "PROCESSING", {"step": "4/4", "message": "Generating Negotiation Brief PDF"})
        pdf_filename = f"brief_{contract_id}.pdf"
        output_pdf_path = os.path.join("storage", "briefs", pdf_filename)
        
        brief_path = generate_negotiation_brief_pdf(
            contract_data=contract,
            pvc=pvc_schema,
            breakdown=breakdown,
            total_score=total_score,
            output_path=output_pdf_path
        )
        
        # 7. Complete & Update Records
        duration_ms = int((time.time() - start_time) * 1000)
        
        contract_updates = {
            "extraction_status": "COMPLETE",
            "extraction_completed_at": datetime.utcnow().isoformat(),
            "extraction_method": extract_method,
            "extraction_quality_score": quality_score,
            "extraction_confidence": min(val_schema.field_confidence_scores.values()) if val_schema.field_confidence_scores else 0.85,
            "pvc_clause_present": pvc_schema.pvc_clause_present,
            "pvc_clause_type": template_code,
            "pvc_formula_json": pvc_schema.model_dump(),
            "commodity_index": pvc_schema.commodity_index,
            "baseline_price": pvc_schema.baseline_price,
            "threshold_pct": pvc_schema.threshold_pct,
            "adjustment_frequency": pvc_schema.adjustment_frequency,
            "cap_pct": pvc_schema.cap_pct,
            "notice_period_days": pvc_schema.notice_period_days,
            "dispute_mechanism": pvc_schema.dispute_mechanism,
            "fairness_score_total": total_score,
            "fairness_breakdown": breakdown.model_dump(),
            "negotiation_brief_pdf_path": f"/storage/briefs/{pdf_filename}",
            "flagged_fields": val_schema.flagged_fields
        }

        # Update in-memory DB
        if contract_id in in_memory_db["contracts"]:
            in_memory_db["contracts"][contract_id].update(contract_updates)
            
        if client:
            try:
                client.table("contracts").update(contract_updates).eq("id", contract_id).execute()
            except Exception as db_err:
                logger.warning(f"Could not update Supabase contracts table: {db_err}")

        # Audit log SUCCESS
        write_task_log(task_id=task_id, reference_id=contract_id, status="SUCCESS", duration_ms=duration_ms, started_at=started_at)
        publish_status_update(contract_id, "COMPLETE", {"message": "Contract intelligence extraction complete!"})
        
        return {"status": "SUCCESS", "contract_id": contract_id, "fairness_score": total_score}

    except Exception as exc:
        duration_ms = int((time.time() - start_time) * 1000)
        logger.error(f"process_contract_task failed for {contract_id}: {exc}")
        
        # Update contract status FAILED
        if contract_id in in_memory_db["contracts"]:
            in_memory_db["contracts"][contract_id]["extraction_status"] = "FAILED"
            
        write_task_log(task_id=task_id, reference_id=contract_id, status="FAILURE", error_msg=str(exc), duration_ms=duration_ms, started_at=started_at)
        publish_status_update(contract_id, "FAILED", {"error": str(exc)})
        raise exc
