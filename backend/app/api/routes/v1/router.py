"""API v1 router aggregating all versioned sub-routers."""

from fastapi import APIRouter

from .environmental_risk import router as environmental_risk_router
from .geospatial import router as geospatial_router
from .guidance import router as guidance_router
from .health import router as health_router
from .monitoring import router as monitoring_router
from .profile import router as profile_router
from .recommendations import router as recommendations_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(geospatial_router)
api_router.include_router(guidance_router)
api_router.include_router(monitoring_router)
api_router.include_router(profile_router)
api_router.include_router(recommendations_router)
api_router.include_router(environmental_risk_router, prefix="/environmental-risk")

__all__ = ["api_router"]
