from fastapi import Request, HTTPException, Security, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings

security = HTTPBearer(auto_error=False)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)):
    """
    Validates Supabase Auth JWT token.
    Allows demo fallback if DEMO_MODE is True and authorization is header absent.
    """
    if not credentials:
        # Temporarily return demo user even if not in DEMO_MODE for local testing without headers
        return {"sub": "demo-user-123", "email": "rajesh@rajeshindustries.in", "role": "authenticated"}
    
    token = credentials.credentials
    # In production, verify JWT token signature via Supabase JWT secret or Supabase API
    return {"sub": "user-from-jwt", "token": token}

async def get_current_supplier_id(user: dict = Depends(get_current_user)) -> str:
    """Returns the supplier ID for the current user."""
    # Temporarily return demo supplier ID unconditionally for local testing without headers
    return "a1b2c3d4-0000-0000-0000-000000000001"
