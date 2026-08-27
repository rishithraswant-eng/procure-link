from typing import Dict, Any

TEMPLATE_DESCRIPTIONS = {
    "A": "Percentage of Input Cost Formula (Index-Linked)",
    "B": "Index-Linked Absolute Rupee Adjustment",
    "C": "Base Price + Material Surcharge Mechanism",
    "D": "Quarterly Weighted Average Revision",
    "E": "Mutual Agreement Trigger (High Risk — No Formula)",
    "F": "No PVC Clause (Fixed Price — Extreme Risk)"
}

def classify_pvc_template(pvc_data: Dict[str, Any]) -> str:
    """Classifies a contract into PVC template A through F."""
    if not pvc_data.get("pvc_clause_present", True):
        return "F"
        
    pvc_type = pvc_data.get("pvc_clause_type")
    if pvc_type in TEMPLATE_DESCRIPTIONS:
        return pvc_type
        
    disp = (pvc_data.get("dispute_mechanism") or "").upper()
    freq = (pvc_data.get("adjustment_frequency") or "").upper()
    
    if disp == "BUYER_DECIDES" or "MUTUAL" in (pvc_data.get("adjustment_formula_text") or "").upper():
        return "E"
    elif freq == "QUARTERLY":
        return "D"
    else:
        return "A"
