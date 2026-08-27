from typing import Optional
from pydantic import BaseModel, EmailStr

class SupplierCreate(BaseModel):
    gstin: str
    company_name: str
    owner_name: Optional[str] = None
    state: str = "Maharashtra"
    city: Optional[str] = "Mumbai"
    language_preference: str = "hi"
    mobile: str
    email: str
    whatsapp_number: Optional[str] = None

class SupplierResponse(BaseModel):
    id: str
    gstin: str
    company_name: str
    owner_name: Optional[str] = None
    state: str
    language_preference: str
    mobile: str
    email: str
    onboarding_complete: bool = True
