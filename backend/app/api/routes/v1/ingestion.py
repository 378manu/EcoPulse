"""API v1 ingestion trigger routes."""

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database import SessionLocal
from backend.app.services.ingestion import IngestionService

router = APIRouter(tags=["ingestion"])


def _get_service() -> IngestionService:
    """Construct an IngestionService with the app's session factory."""
    return IngestionService(session_factory=SessionLocal)


@router.post("/ingestion/open-meteo", summary="Trigger Open-Meteo ingestion")
async def trigger_open_meteo(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    service: IngestionService = Depends(_get_service),
):
    """Fetch and persist Open-Meteo weather observations for given coordinates."""
    try:
        result = await service.ingest_open_meteo(latitude, longitude)
        return {"ok": True, "data": result}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ingestion failed: {exc}") from exc


@router.post("/ingestion/open-aq", summary="Trigger OpenAQ ingestion")
async def trigger_openaq(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    service: IngestionService = Depends(_get_service),
):
    """Fetch and persist OpenAQ air quality measurements for given coordinates."""
    try:
        result = await service.ingest_openaq(latitude, longitude)
        return {"ok": True, "data": result}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ingestion failed: {exc}") from exc


@router.post("/ingestion/overpass", summary="Trigger Overpass geographic context ingestion")
async def trigger_overpass(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    service: IngestionService = Depends(_get_service),
):
    """Fetch and persist OpenStreetMap geographic context via Overpass for given coordinates."""
    try:
        result = await service.ingest_geographic_context(latitude, longitude)
        return {"ok": True, "data": result}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ingestion failed: {exc}") from exc
