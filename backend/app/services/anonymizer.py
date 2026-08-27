import re

def anonymize_contract_text(raw_text: str, supplier_name: str = None, buyer_name: str = None) -> str:
    """
    Anonymizes contract text before passing to LLM APIs.
    Replaces supplier name with [PARTY_A] and buyer name with [PARTY_B].
    Redacts emails, mobile numbers, and GSTINs.
    """
    text = raw_text
    
    if supplier_name and len(supplier_name) > 2:
        text = re.sub(re.escape(supplier_name), "[PARTY_A]", text, flags=re.IGNORECASE)
        
    if buyer_name and len(buyer_name) > 2:
        text = re.sub(re.escape(buyer_name), "[PARTY_B]", text, flags=re.IGNORECASE)
        
    # Anonymize emails
    text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[EMAIL_REDACTED]', text)
    
    # Anonymize Indian phone numbers (10 digits with optional +91 prefix)
    text = re.sub(r'(\+91[\-\s]?)?[6-9]\d{9}', '[PHONE_REDACTED]', text)
    
    # Anonymize GSTIN numbers (15 character format)
    text = re.sub(r'\b\d{2}[A-Z]{5}\d{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}\b', '[GSTIN_REDACTED]', text)
    
    return text
