"""API v1 Location-Based Environmental Monitoring routes (Feature 1)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import SessionLocal, get_db
from backend.app.models import DataSource, EnvironmentalObservation, Location
from backend.app.schemas.monitoring import (
    DelhiSnapshotLocation,
    DelhiSnapshotLocationsResponse,
    LocationMonitoringData,
    LocationMonitoringRequest,
    LocationMonitoringResponse,
    MetricObservation,
    RecommendationResult,
    RiskSummary,
)
from backend.app.services.geospatial.h3_service import DEFAULT_RESOLUTION, latlng_to_cell
from backend.app.services.ingestion import IngestionService, to_measurement_type
from backend.app.services.recommendations import evaluate_recommendations
from backend.app.services.risk.compound_stress import calculate_csi
from backend.app.services.risk.heat_stress import calculate_heat_stress_risk
from backend.app.services.risk.pollution_risk import calculate_air_pollution_risk

router = APIRouter(tags=["monitoring"])

WEATHER_EXPECTED: List[tuple[str, str]] = [
    ("temperature", "°C"),
    ("apparent_temperature", "°C"),
    ("relative_humidity", "%"),
    ("rainfall", "mm"),
    ("wind_speed", "km/h"),
    ("uv_index", "dimensionless"),
]

AIR_QUALITY_EXPECTED: List[tuple[str, str]] = [
    ("pm2.5", "µg/m³"),
    ("pm10", "µg/m³"),
    ("no2", "µg/m³"),
    ("co", "µg/m³"),
    ("o3", "µg/m³"),
    ("so2", "µg/m³"),
]


def _get_ingestion_service() -> IngestionService:
    return IngestionService(session_factory=SessionLocal)


def _records_to_metric_map(
    records: List[dict[str, Any]],
    expected_params: List[tuple[str, str]],
    default_source: str,
    default_source_label: str,
) -> Dict[str, MetricObservation]:
    by_param: Dict[str, dict[str, Any]] = {}
    for rec in records:
        p = rec.get("parameter_name")
        if p and p not in by_param:
            by_param[p] = rec

    metrics: Dict[str, MetricObservation] = {}
    for param, default_unit in expected_params:
        rec = by_param.get(param)
        if rec is None or rec.get("measured_value") is None:
            metrics[param] = MetricObservation(
                parameter=param,
                value=None,
                unit=default_unit,
                source=default_source,
                source_label=default_source_label,
                timestamp=None,
                measurement_type="UNKNOWN",
                status="unavailable",
            )
        else:
            src_meta = rec.get("source_metadata") or {}
            metrics[param] = MetricObservation(
                parameter=param,
                value=float(rec["measured_value"]),
                unit=rec.get("unit") or default_unit,
                source=rec.get("provider") or default_source,
                source_label=src_meta.get("source_name") or default_source_label,
                timestamp=rec.get("observation_ts"),
                measurement_type=rec.get("measurement_type") or to_measurement_type(rec.get("data_type")),
                status="available",
            )
    return metrics


def _build_monitoring_payload(
    latitude: float,
    longitude: float,
    weather_records: List[dict[str, Any]],
    aq_records: List[dict[str, Any]],
    persisted: int,
    provider_errors: Dict[str, str],
) -> LocationMonitoringData:
    weather_map = _records_to_metric_map(
        weather_records,
        WEATHER_EXPECTED,
        default_source="open-meteo",
        default_source_label="Open-Meteo Weather (NWP model)",
    )
    aq_map = _records_to_metric_map(
        aq_records,
        AIR_QUALITY_EXPECTED,
        default_source="open-meteo-air-quality",
        default_source_label="Open-Meteo Air Quality (CAMS model-based, not official sensor)",
    )

    # Prepare observations for backend-only risk & CSI calculation
    air_obs = {
        k: {"mean": m.value, "unit": m.unit, "count": 1}
        for k, m in aq_map.items()
        if m.status == "available" and m.value is not None
    }
    air_risk = calculate_air_pollution_risk(air_obs) if air_obs else None
    if air_risk is not None and air_risk.get("overall_score") is None:
        air_risk = None

    heat_obs = {}
    for k in ("temperature", "relative_humidity", "apparent_temperature", "wind_speed"):
        m = weather_map.get(k)
        if m and m.status == "available" and m.value is not None:
            val = m.value / 3.6 if (k == "wind_speed" and m.unit == "km/h") else m.value
            unit = "m/s" if (k == "wind_speed" and m.unit == "km/h") else m.unit
            heat_obs[k] = {"mean": val, "unit": unit, "count": 1}
    heat_risk = calculate_heat_stress_risk(heat_obs) if heat_obs else None
    if heat_risk is not None and heat_risk.get("overall_score") is None:
        heat_risk = None

    csi = calculate_csi(air_risk, heat_risk)

    flat_metrics: Dict[str, Optional[float]] = {}
    for k, m in weather_map.items():
        flat_metrics[k] = m.value
    for k, m in aq_map.items():
        flat_metrics[k] = m.value

    rec_result = evaluate_recommendations(
        metrics=flat_metrics,
        air_risk_score=air_risk.get("overall_score") if air_risk else None,
        heat_risk_score=heat_risk.get("overall_score") if heat_risk else None,
        csi_score=csi.get("csi") if csi else None,
    )

    h3_cell = latlng_to_cell(latitude, longitude, DEFAULT_RESOLUTION)

    return LocationMonitoringData(
        latitude=latitude,
        longitude=longitude,
        h3_index=h3_cell,
        weather=weather_map,
        air_quality=aq_map,
        risk=RiskSummary(
            air_pollution_risk=air_risk,
            heat_stress_risk=heat_risk,
            compound_stress=csi,
        ),
        recommendations=RecommendationResult(**rec_result),
        persisted_observations=persisted,
        provider_errors=provider_errors,
        retrieved_at=datetime.now(timezone.utc).isoformat(),
        disclaimer=(
            "Environmental monitoring and prototype CSI are for informational use only. "
            "Open-Meteo air quality data is model-based (CAMS), not official sensor measurements. "
            "Not a medical diagnosis tool."
        ),
    )


@router.post(
    "/monitoring/location",
    response_model=LocationMonitoringResponse,
    summary="Fetch, normalize, store, and return live Open-Meteo weather and air quality for coordinates",
)
async def monitor_location(
    body: LocationMonitoringRequest,
    service: IngestionService = Depends(_get_ingestion_service),
):
    """Validate coordinates, fetch current weather & model-based air quality from
    Open-Meteo, normalize and store observations in PostgreSQL, calculate backend
    risk/CSI scores, and evaluate deterministic recommendations."""
    result = await service.ingest_location_monitoring(body.latitude, body.longitude)
    if (
        not result["weather_records"]
        and not result["air_quality_records"]
        and result["errors"]
    ):
        raise HTTPException(
            status_code=502,
            detail=f"Unable to fetch environmental data from Open-Meteo: {result['errors']}",
        )

    payload = _build_monitoring_payload(
        latitude=body.latitude,
        longitude=body.longitude,
        weather_records=result["weather_records"],
        aq_records=result["air_quality_records"],
        persisted=result["new_observations"],
        provider_errors=result["errors"],
    )
    return LocationMonitoringResponse(ok=True, data=payload)


@router.get(
    "/monitoring/latest",
    response_model=LocationMonitoringResponse,
    summary="Get latest stored environmental monitoring observations near coordinates",
)
def get_latest_monitoring(
    latitude: float = Query(..., ge=-90.0, le=90.0, description="Latitude [-90, 90]"),
    longitude: float = Query(..., ge=-180.0, le=180.0, description="Longitude [-180, 180]"),
    radius_km: float = Query(10.0, gt=0.0, le=100.0, description="Search radius in kilometres"),
    db: Session = Depends(get_db),
):
    """Query PostgreSQL using PostGIS ``ST_DWithin`` (GiST spatial index) for the
    most recent stored observations near the given coordinates."""
    point_geog = func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326)
    stmt = (
        select(EnvironmentalObservation, DataSource.provider)
        .join(Location, EnvironmentalObservation.location_id == Location.id)
        .join(DataSource, EnvironmentalObservation.data_source_id == DataSource.id)
        .where(
            Location.geom.is_not(None),
            func.ST_DWithin(Location.geom, point_geog, radius_km * 1000.0),
        )
        .order_by(EnvironmentalObservation.observation_ts.desc())
        .limit(200)
    )
    rows = db.execute(stmt).fetchall()
    if not rows:
        raise HTTPException(
            status_code=404,
            detail=f"No stored observations found within {radius_km} km of ({latitude}, {longitude}).",
        )

    weather_records: List[dict[str, Any]] = []
    aq_records: List[dict[str, Any]] = []
    seen: set[str] = set()
    aq_params = {"pm2.5", "pm25", "pm10", "no2", "co", "o3", "so2"}

    for obs, provider in rows:
        p = obs.parameter_name
        if p in seen:
            continue
        seen.add(p)
        meta = obs.additional_metadata or {}
        rec = {
            "parameter_name": "pm2.5" if p == "pm25" else p,
            "measured_value": obs.measured_value,
            "unit": obs.unit,
            "observation_ts": obs.observation_ts.isoformat() if obs.observation_ts else None,
            "provider": provider,
            "data_type": meta.get("data_type", "unknown"),
            "measurement_type": meta.get("measurement_type") or to_measurement_type(meta.get("data_type")),
            "source_metadata": meta.get("source_metadata") or {},
        }
        if p.lower() in aq_params:
            aq_records.append(rec)
        else:
            weather_records.append(rec)

    payload = _build_monitoring_payload(
        latitude=latitude,
        longitude=longitude,
        weather_records=weather_records,
        aq_records=aq_records,
        persisted=0,
        provider_errors={},
    )
    return LocationMonitoringResponse(ok=True, data=payload)


_DELHI_LOCATIONS_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "delhi_locations.json")
)


def _load_delhi_locations() -> List[Dict[str, Any]]:
    try:
        with open(_DELHI_LOCATIONS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except OSError:
        return []


def _find_matching_snapshot_location(
    db: Session,
    location_name: Optional[str],
    latitude: Optional[float],
    longitude: Optional[float],
) -> tuple[str, float, float, Optional[Location]]:
    delhi_points = _load_delhi_locations()
    matched_cfg: Optional[Dict[str, Any]] = None

    if location_name:
        target = location_name.strip().lower()
        for pt in delhi_points:
            if str(pt.get("name", "")).strip().lower() == target or str(pt.get("id", "")).strip().lower() == target:
                matched_cfg = pt
                break

    if matched_cfg is None and latitude is not None and longitude is not None:
        for pt in delhi_points:
            if (
                abs(float(pt["latitude"]) - float(latitude)) < 0.002
                and abs(float(pt["longitude"]) - float(longitude)) < 0.002
            ):
                matched_cfg = pt
                break

    resolved_name = (
        str(matched_cfg["name"])
        if matched_cfg is not None
        else (location_name.strip() if location_name else "Selected Location")
    )
    resolved_lat = float(matched_cfg["latitude"]) if matched_cfg is not None else float(latitude or 28.6327)
    resolved_lon = float(matched_cfg["longitude"]) if matched_cfg is not None else float(longitude or 77.2197)

    loc_row: Optional[Location] = None
    if resolved_name:
        loc_row = (
            db.query(Location)
            .filter(Location.name == resolved_name, Location.location_type == "delhi_snapshot")
            .first()
        )
    if loc_row is None and latitude is not None and longitude is not None:
        loc_row = (
            db.query(Location)
            .filter(
                func.abs(Location.latitude - resolved_lat) < 0.002,
                func.abs(Location.longitude - resolved_lon) < 0.002,
            )
            .first()
        )
    elif loc_row is None and matched_cfg is not None:
        loc_row = (
            db.query(Location)
            .filter(
                func.abs(Location.latitude - resolved_lat) < 0.002,
                func.abs(Location.longitude - resolved_lon) < 0.002,
            )
            .first()
        )

    return resolved_name, resolved_lat, resolved_lon, loc_row


@router.get(
    "/monitoring/snapshots/locations",
    response_model=DelhiSnapshotLocationsResponse,
    summary="List configured Delhi snapshot locations with latest collection status",
)
def list_snapshot_locations(db: Session = Depends(get_db)):
    """Return the configured Delhi snapshot points and when each was last collected."""
    delhi_points = _load_delhi_locations()
    items: List[DelhiSnapshotLocation] = []

    for pt in delhi_points:
        name = str(pt["name"])
        lat = float(pt["latitude"])
        lon = float(pt["longitude"])
        _, _, _, loc_row = _find_matching_snapshot_location(db, name, lat, lon)
        latest_ts: Optional[datetime] = None
        if loc_row is not None:
            latest_ts = db.execute(
                select(func.max(EnvironmentalObservation.collected_at)).where(
                    EnvironmentalObservation.location_id == loc_row.id,
                    EnvironmentalObservation.collected_at.is_not(None),
                )
            ).scalar()

        items.append(
            DelhiSnapshotLocation(
                id=str(pt["id"]),
                name=name,
                district=str(pt.get("district") or "Delhi NCR"),
                latitude=lat,
                longitude=lon,
                verified=bool(pt.get("verified", True)),
                coordinate_status=pt.get("coordinate_status"),
                has_snapshot=latest_ts is not None,
                latest_collected_at=latest_ts.isoformat() if latest_ts else None,
            )
        )

    return DelhiSnapshotLocationsResponse(ok=True, data=items)


@router.get(
    "/monitoring/snapshot",
    response_model=LocationMonitoringResponse,
    summary="Read stored Delhi Open-Meteo snapshot observations for a location",
)
def get_snapshot_monitoring(
    location_name: Optional[str] = Query(None, description="Delhi snapshot location name or ID"),
    latitude: Optional[float] = Query(None, ge=-90.0, le=90.0),
    longitude: Optional[float] = Query(None, ge=-180.0, le=180.0),
    db: Session = Depends(get_db),
):
    """Read only stored snapshot observations (``collected_at IS NOT NULL``) for a location.

    Missing fields remain ``Not available`` (``None``) and never default to 0.
    If no snapshot exists for the location, returns unavailable metrics with
    ``has_snapshot=False`` and ``snapshot_message='No snapshot for this location'``.
    """
    if not location_name and (latitude is None or longitude is None):
        raise HTTPException(
            status_code=400,
            detail="Provide location_name or both latitude and longitude.",
        )

    resolved_name, resolved_lat, resolved_lon, loc_row = _find_matching_snapshot_location(
        db, location_name, latitude, longitude
    )

    latest_collected_at: Optional[datetime] = None
    rows: List[Any] = []
    if loc_row is not None:
        latest_collected_at = db.execute(
            select(func.max(EnvironmentalObservation.collected_at)).where(
                EnvironmentalObservation.location_id == loc_row.id,
                EnvironmentalObservation.collected_at.is_not(None),
            )
        ).scalar()
        if latest_collected_at is not None:
            stmt = (
                select(EnvironmentalObservation, DataSource.provider)
                .join(DataSource, EnvironmentalObservation.data_source_id == DataSource.id)
                .where(
                    EnvironmentalObservation.location_id == loc_row.id,
                    EnvironmentalObservation.collected_at == latest_collected_at,
                )
            )
            rows = db.execute(stmt).fetchall()

    if latest_collected_at is None or not rows:
        payload = _build_monitoring_payload(
            latitude=resolved_lat,
            longitude=resolved_lon,
            weather_records=[],
            aq_records=[],
            persisted=0,
            provider_errors={},
        )
        payload.data_source_mode = "snapshot"
        payload.location_name = resolved_name
        payload.has_snapshot = False
        payload.snapshot_collected_at = None
        payload.snapshot_message = "No snapshot for this location"
        return LocationMonitoringResponse(ok=True, data=payload)

    weather_records: List[dict[str, Any]] = []
    aq_records: List[dict[str, Any]] = []
    aq_params = {"pm2.5", "pm25", "pm10", "no2", "co", "o3", "so2"}

    for obs, provider in rows:
        p = obs.parameter_name
        meta = obs.additional_metadata or {}
        collected_iso = obs.collected_at.isoformat() if obs.collected_at else None
        obs_iso = obs.observation_ts.isoformat() if obs.observation_ts else collected_iso
        rec = {
            "parameter_name": "pm2.5" if p == "pm25" else p,
            "measured_value": obs.measured_value,
            "unit": obs.unit,
            "observation_ts": obs_iso,
            "provider": provider,
            "data_type": meta.get("data_type", "modelled"),
            "measurement_type": (
                obs.measurement_type
                or meta.get("measurement_type")
                or to_measurement_type(meta.get("data_type"))
            ),
            "source_metadata": (
                {"source_name": meta["source_name"]}
                if isinstance(meta, dict) and meta.get("source_name")
                else (meta.get("source_metadata") or {})
            ),
        }
        if p.lower() in aq_params:
            aq_records.append(rec)
        else:
            weather_records.append(rec)

    payload = _build_monitoring_payload(
        latitude=resolved_lat,
        longitude=resolved_lon,
        weather_records=weather_records,
        aq_records=aq_records,
        persisted=0,
        provider_errors={},
    )
    snapshot_iso = latest_collected_at.isoformat()
    payload.data_source_mode = "snapshot"
    payload.location_name = resolved_name
    payload.has_snapshot = True
    payload.snapshot_collected_at = snapshot_iso
    payload.retrieved_at = snapshot_iso
    payload.snapshot_message = None
    return LocationMonitoringResponse(ok=True, data=payload)


__all__ = ["router"]
