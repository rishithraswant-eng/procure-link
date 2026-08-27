import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.supplier import SupplierCreate, SupplierResponse
from app.core.auth import get_current_user
from app.core.database import get_supabase, in_memory_db

router = APIRouter()

@router.post("/suppliers", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
async def create_supplier(payload: SupplierCreate, current_user: dict = Depends(get_current_user)):
    """Registers a new MSME Supplier profile."""
    supplier_id = str(uuid.uuid4())
    supplier_data = {
        "id": supplier_id,
        "auth_user_id": current_user.get("sub", supplier_id),
        "gstin": payload.gstin,
        "company_name": payload.company_name,
        "owner_name": payload.owner_name,
        "state": payload.state,
        "city": payload.city,
        "language_preference": payload.language_preference,
        "mobile": payload.mobile,
        "email": payload.email,
        "whatsapp_number": payload.whatsapp_number,
        "gstin_verified": False,
        "onboarding_complete": False
    }
    
    in_memory_db["suppliers"][supplier_id] = supplier_data
    
    client = get_supabase()
    if client:
        try:
            client.table("suppliers").insert(supplier_data).execute()
        except Exception as e:
            pass # Fall back to memory store if DB unconfigured
            
    return SupplierResponse(**supplier_data)
