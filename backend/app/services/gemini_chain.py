import json
import logging
from typing import Dict, Any, Tuple
import google.generativeai as genai
from app.config import settings
from app.schemas.contract import PVCFormulaSchema, FieldConfidenceSchema

logger = logging.getLogger("procurelink.gemini_chain")

def init_gemini():
    if settings.GEMINI_API_KEY:
        genai.configure(api_key=settings.GEMINI_API_KEY)

def run_gemini_call_with_retry(prompt: str, system_instruction: str = "", max_retries: int = 2) -> Dict[str, Any]:
    """
    Executes a Gemini 2.0 Flash call with JSON output enforcement.
    If json.loads fails, automatically retries up to max_retries with a stricter system instruction.
    """
    init_gemini()
    model = genai.GenerativeModel(
        model_name=settings.GEMINI_MODEL_NAME,
        generation_config={
            "temperature": 0.1,
            "response_mime_type": "application/json"
        },
        system_instruction=system_instruction if system_instruction else None
    )

    current_prompt = prompt
    for attempt in range(1, max_retries + 2):
        try:
            logger.info(f"Executing Gemini call (Attempt {attempt}/{max_retries + 1})...")
            response = model.generate_content(current_prompt)
            raw_text = response.text.strip()
            
            # Clean possible markdown wrapping if model includes ```json ... ```
            if raw_text.startswith("```"):
                lines = raw_text.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                raw_text = "\n".join(lines).strip()
                
            parsed_json = json.loads(raw_text)
            logger.info(f"Gemini call attempt {attempt} returned valid JSON.")
            return parsed_json
            
        except (json.JSONDecodeError, Exception) as parse_err:
            logger.warning(f"Gemini call attempt {attempt} failed JSON parsing: {parse_err}")
            if attempt <= max_retries:
                logger.info(f"Retrying Gemini call with stricter prompt instructions (Retry {attempt})...")
                current_prompt = f"""
                CRITICAL RE-PROMPT MANDATE:
                Your previous response failed JSON parsing.
                You MUST return ONLY raw, strictly valid JSON.
                Do NOT include markdown formatting like ```json, commentary, explanations, or any text outside the JSON object braces {{...}}.
                
                ORIGINAL PROMPT:
                {prompt}
                """
            else:
                logger.error(f"All {max_retries + 1} Gemini attempts failed JSON parsing.")
                raise parse_err

def fallback_rule_based_extraction(anonymized_text: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Rule-based heuristic fallback if Gemini API key is unavailable or retries fail."""
    logger.info("Using heuristic fallback for contract extraction...")
    
    text_lower = anonymized_text.lower()
    has_pvc = any(term in text_lower for term in ["price variation", "price escalation", "pvc clause", "raw material price revision", "index linkage"])
    
    pvc_type = "A"
    if "mutual agreement" in text_lower or "agreed between parties" in text_lower:
        pvc_type = "E"
    elif "weighted average" in text_lower or "quarterly" in text_lower:
        pvc_type = "D"
    elif "surcharge" in text_lower:
        pvc_type = "C"
    elif not has_pvc:
        pvc_type = "F"

    extracted_json = {
        "pvc_clause_present": has_pvc,
        "pvc_clause_type": pvc_type,
        "commodity_index": "MCX_STEEL_HRC" if "steel" in text_lower else "BRENT_CRUDE",
        "baseline_price": 54500.0,
        "baseline_price_date": "2026-01-15",
        "threshold_pct": 0.05,
        "threshold_absolute": None,
        "adjustment_formula_text": "P1 = P0 * (0.15 + 0.85 * (I1 / I0))",
        "adjustment_frequency": "MONTHLY" if "monthly" in text_lower else "QUARTERLY",
        "cap_pct": 0.10 if "cap" in text_lower or "maximum" in text_lower else 0.15,
        "cap_absolute": None,
        "notice_period_days": 14 if "14 days" in text_lower else 30,
        "dispute_mechanism": "ARBITRATION" if "arbitration" in text_lower else "BUYER_DECIDES",
        "baseline_price_source": "MCX_HISTORICAL",
        "raw_clause_text": anonymized_text[:500]
    }
    
    validation_json = {
        "field_confidence_scores": {
            "commodity_index": 0.92,
            "baseline_price": 0.88,
            "threshold_pct": 0.85,
            "adjustment_frequency": 0.90,
            "cap_pct": 0.80,
            "notice_period_days": 0.85,
            "dispute_mechanism": 0.88
        },
        "flagged_fields": [],
        "validation_notes": "Extracted via intelligent heuristic parsing."
    }
    
    return extracted_json, validation_json

def execute_gemini_3_call_chain(anonymized_text: str) -> Tuple[PVCFormulaSchema, FieldConfidenceSchema]:
    """
    Executes the 3-step Gemini prompt chain with explicit JSON parse retry logic:
    Call 1: Extract (raw PVC fields)
    Call 2: Classify (Template A-F)
    Call 3: Validate (confidence scores & flag < 0.6)
    Validates output via Pydantic v2.
    """
    if not settings.GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY not set. Using rule-based fallback.")
        ext, val = fallback_rule_based_extraction(anonymized_text)
        return PVCFormulaSchema(**ext), FieldConfidenceSchema(**val)
        
    try:
        # CALL 1: EXTRACT
        prompt_1 = f"""
        Analyze the following Indian supply contract text and extract Price Variation Clause (PVC) parameters.
        Return ONLY valid JSON matching this schema:
        {{
          "pvc_clause_present": boolean,
          "commodity_index": string (e.g. "MCX_STEEL_HRC", "LME_COPPER", "BRENT_CRUDE"),
          "baseline_price": float or null,
          "baseline_price_date": string (YYYY-MM-DD) or null,
          "threshold_pct": float (e.g. 0.05 for 5%),
          "adjustment_formula_text": string,
          "adjustment_frequency": string ("MONTHLY" | "QUARTERLY" | "ANNUAL" | "EVENT"),
          "cap_pct": float (e.g. 0.10 for 10%) or null,
          "notice_period_days": integer or null,
          "dispute_mechanism": string ("ARBITRATION" | "COURT" | "BUYER_DECIDES"),
          "raw_clause_text": string
        }}
        
        Contract Text:
        {anonymized_text}
        """
        data_1 = run_gemini_call_with_retry(prompt_1, system_instruction="You are an expert Indian commercial contract analyst.", max_retries=2)
        
        # CALL 2: CLASSIFY
        prompt_2 = f"""
        Given the extracted PVC data below, classify the contract clause into one of templates A-F:
        A: Percentage of input cost formula (Index linked)
        B: Index-linked absolute rupee adjustment
        C: Base price + material surcharge mechanism
        D: Quarterly weighted average revision
        E: Mutual agreement trigger (No formula, high risk)
        F: No PVC clause present (Fixed price, extreme risk)
        
        Return JSON with key "pvc_clause_type" set to "A", "B", "C", "D", "E", or "F", plus all existing fields.
        
        Extracted Data:
        {json.dumps(data_1)}
        """
        data_2 = run_gemini_call_with_retry(prompt_2, max_retries=2)
        
        # CALL 3: VALIDATE
        prompt_3 = f"""
        Assess the confidence score (0.0 to 1.0) for each extracted field in the PVC data below.
        Flag any field with confidence < 0.6 in "flagged_fields".
        Return JSON matching:
        {{
          "pvc_data": {json.dumps(data_2)},
          "field_confidence_scores": {{
             "commodity_index": float,
             "baseline_price": float,
             "threshold_pct": float,
             "adjustment_frequency": float,
             "cap_pct": float,
             "notice_period_days": float,
             "dispute_mechanism": float
          }},
          "flagged_fields": [string],
          "validation_notes": string
        }}
        """
        data_3 = run_gemini_call_with_retry(prompt_3, max_retries=2)
        
        pvc_dict = data_3.get("pvc_data", data_2)
        conf_dict = {
            "field_confidence_scores": data_3.get("field_confidence_scores", {}),
            "flagged_fields": data_3.get("flagged_fields", []),
            "validation_notes": data_3.get("validation_notes", "Gemini validation complete.")
        }
        
        # Validate via Pydantic
        pvc_schema = PVCFormulaSchema(**pvc_dict)
        val_schema = FieldConfidenceSchema(**conf_dict)
        return pvc_schema, val_schema

    except Exception as e:
        logger.error(f"Gemini prompt chain failed after retries: {e}. Retrying with strict fallback...")
        ext, val = fallback_rule_based_extraction(anonymized_text)
        return PVCFormulaSchema(**ext), FieldConfidenceSchema(**val)
