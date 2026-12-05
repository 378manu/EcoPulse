"""API v1 router aggregating all versioned sub-routers."""

from fastapi import APIRouter

from .health import router as health_router
from .ingestion import router as ingestion_router
from .observations import router as observations_router
from .geospatial import router as geospatial_router
from .environmental_risk import router as environmental_risk_router
from .monitoring import router as monitoring_router
from .recommendations import router as recommendations_router
from .simulation import router as simulation_router
api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(observations_router)
api_router.include_router(ingestion_router)
api_router.include_router(geospatial_router)
api_router.include_router(monitoring_router)
api_router.include_router(recommendations_router)
api_router.include_router(environmental_risk_router, prefix="/environmental-risk")
api_router.include_router(simulation_router, prefix="/simulation")

__all__ = ["api_router"]