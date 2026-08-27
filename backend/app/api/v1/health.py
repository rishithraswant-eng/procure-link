from fastapi import APIRouter
from app.config import settings

router = APIRouter()

@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "procurelink-api",
        "version": "1.0.0",
        "gemini_model": settings.GEMINI_MODEL_NAME,
        "demo_mode": settings.DEMO_MODE
    }
