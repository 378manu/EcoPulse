"""API v1 observations routes."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.app.models import DataSource, EnvironmentalObservation, Location

router = APIRouter(tags=["observations"])


def _get_or_create_location(db: Session, latitude: float, longitude: float) -> Location:
    """Get an existing location or create a new one from coordinates."""
    stmt = select(Location).where(
        Location.latitude == latitude,
        Location.longitude == longitude,
    )
    loc = db.scalar(stmt)
    if loc is not None:
        return loc
    loc_type = "station" if abs(latitude) > 15 else "monitoring_point"
    loc = Location(
        name=f"Point ({latitude},{longitude})",
        latitude=latitude,
        longitude=longitude,
        location_type=loc_type,
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return loc


def _get_or_create_default_data_source(db: Session) -> DataSource:
    """Get or create a default data source."""
    ds = db.scalar(select(DataSource).where(DataSource.name == "open-meteo-default"))
    if ds is None:
        ds = DataSource(
            name="open-meteo-default",
            provider="open-meteo",
            source_type="external",
            is_active=True,
        )
        db.add(ds)
        db.commit()
        db.refresh(ds)
    return ds


@router.post("/observations", summary="Create an environmental observation")
def create_observation(
    parameter_name: str,
    measured_value: float,
    unit: str,
    observation_ts: str,
    latitude: float,
    longitude: float,
    db: Session = Depends(get_db),
):
    """Persist a single environmental observation.

    A Location matching the coordinates is auto-created if missing, and a
    default DataSource is used.
    """
    try:
        parsed = datetime.fromisoformat(observation_ts)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        else:
            parsed = parsed.astimezone(timezone.utc)
    except (ValueError, TypeError):
        raise HTTPException(status_code=400, detail="Invalid observation_ts format, use ISO-8601")

    loc = _get_or_create_location(db, latitude, longitude)
    ds = _get_or_create_default_data_source(db)

    obs = EnvironmentalObservation(
        parameter_name=parameter_name,
        measured_value=measured_value,
        unit=unit,
        original_unit=None,
        observation_ts=parsed,
        quality_status="raw",
        data_source_id=ds.id,
        location_id=loc.id,
        additional_metadata={
            "provider": "api-create",
            "source_url": "",
            "latitude": latitude,
            "longitude": longitude,
        },
    )
    db.add(obs)
    db.commit()
    db.refresh(obs)

    return {
        "ok": True,
        "data": {
            "observation_id": str(obs.id),
            "parameter_name": obs.parameter_name,
            "measured_value": obs.measured_value,
            "unit": obs.unit,
            "observation_ts": obs.observation_ts.isoformat() if obs.observation_ts else None,
            "latitude": (obs.additional_metadata or {}).get("latitude", latitude),
            "longitude": (obs.additional_metadata or {}).get("longitude", longitude),
        },
        "meta": {"observation_id": str(obs.id)},
    }


@router.get("/observations", summary="List environmental observations with filters")
def list_observations(
    parameter_name: str | None = None,
    min_value: float | None = None,
    max_value: float | None = None,
    db: Session = Depends(get_db),
):
    """List observations, optionally filtered by parameter name and value range."""
    q = db.query(EnvironmentalObservation)
    if parameter_name is not None:
        q = q.filter(EnvironmentalObservation.parameter_name == parameter_name)
    if min_value is not None:
        q = q.filter(EnvironmentalObservation.measured_value >= min_value)
    if max_value is not None:
        q = q.filter(EnvironmentalObservation.measured_value <= max_value)
    rows = q.order_by(EnvironmentalObservation.observation_ts.desc()).all()

    result = []
    for r in rows:
        result.append(
            {
                "id": str(r.id),
                "parameter_name": r.parameter_name,
                "measured_value": r.measured_value,
                "unit": r.unit,
                "observation_ts": r.observation_ts.isoformat() if r.observation_ts else None,
                "latitude": (r.additional_metadata or {}).get("latitude"),
                "longitude": (r.additional_metadata or {}).get("longitude"),
                "quality_status": r.quality_status,
                "data_source_id": str(r.data_source_id) if r.data_source_id else None,
                "location_id": str(r.location_id) if r.location_id else None,
            }
        )

    return {"ok": True, "data": {"observations": result}}
