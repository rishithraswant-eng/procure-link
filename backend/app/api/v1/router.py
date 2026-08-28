from fastapi import APIRouter
from app.api.v1 import health, suppliers, contracts, monitoring, buyers, claims, supplyiq

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(suppliers.router, tags=["Suppliers"])
api_router.include_router(contracts.router, tags=["Contracts"])
api_router.include_router(monitoring.router, tags=["Monitoring"])
api_router.include_router(buyers.router, tags=["Buyers"])
api_router.include_router(claims.router, tags=["Claims"])
api_router.include_router(supplyiq.router, tags=["SupplyIQ"])
