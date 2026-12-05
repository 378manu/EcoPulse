"""Cell-level service: aggregate observations by H3 cell and compute
per-cell air pollution risk, heat stress risk, and the compound stress
index (CSI) for each cell.

All computations reuse the standalone service modules; this module only
orcheates them per cell and adds cell-level metadata (centre
coordinates, GeoJSON polygon, freshness, provenance, readiness, and
missing reasons).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from .h3_service import (
    DEFAULT_RESOLUTION,
    cell_edge_length_km,
    cell_to_geojson,
    cell_to_latlng,
    get_neighbours,
    latlng_to_cell,
)
from ..aggregation import aggregate_observations
from ..risk.pollution_risk import calculate_air_pollution_risk
from ..risk.heat_stress import MIN_VALID_HEAT_PARAMS, calculate_heat_stress_risk
from ..risk.compound_stress import calculate_csi

# Pollutant parameter names (external naming) that belong to air pollution risk.
AIR_POLLUTANT_PARAMS = {
    "pm25", "pm2.5", "pm10", "no2", "so2", "co", "o3", "nitrogen_dioxide",
    "sulfur_dioxide", "carbon_monoxide", "ozone",
}

# Heat parameter names (external naming) that belong to heat stress risk.
HEAT_PARAMS = {"temperature", "relative_humidity", "apparent_temperature", "wind_speed"}


def _param_key(name: str) -> str:
    """Normalize a parameter name to a canonical key."""
    return str(name).lower().strip()


def _extract_cell_sources(parameters: Dict[str, Dict]) -> List[Dict[str, Any]]:
    """Collect unique source attribution records across all parameters in a cell."""
    seen: set[tuple[str, str, str]] = set()
    sources: List[Dict[str, Any]] = []
    for agg in parameters.values():
        provider_map = agg.get("source_provider_map") or {}
        m_types = agg.get("measurement_types") or ["UNKNOWN"]
        for src_id, provider in provider_map.items():
            prov_name = provider or "unknown"
            for m_type in m_types:
                key = (str(src_id), prov_name, str(m_type))
                if key in seen:
                    continue
                seen.add(key)
                sources.append(
                    {
                        "source_id": str(src_id),
                        "provider": prov_name,
                        "measurement_type": str(m_type),
                    }
                )
    return sources


def _assess_cell_readiness(
    air_risk: Optional[Dict[str, Any]],
    heat_risk: Optional[Dict[str, Any]],
    raw_heat_obs: Dict[str, Dict],
    raw_air_obs: Dict[str, Dict],
) -> tuple[str, List[str]]:
    """Classify cell readiness_status and explain any missing risk components."""
    missing_reasons: List[str] = []

    air_valid = air_risk is not None and air_risk.get("overall_score") is not None
    heat_valid = heat_risk is not None and heat_risk.get("overall_score") is not None

    if not air_valid:
        if not raw_air_obs:
            missing_reasons.append(
                "Air pollution risk unavailable: no PM2.5, PM10, NO2, CO, O3, or SO2 observations"
            )
        else:
            missing_reasons.append(
                "Air pollution risk unavailable: pollutant measurements were non-numeric or missing"
            )

    if not heat_valid:
        if not raw_heat_obs:
            missing_reasons.append(
                f"Heat stress risk unavailable: no heat observations (need at least {MIN_VALID_HEAT_PARAMS} parameters)"
            )
        else:
            missing_params = (
                heat_risk.get("missing_params")
                if heat_risk
                else sorted(HEAT_PARAMS - {_param_key(k) for k in raw_heat_obs})
            )
            missing_reasons.append(
                f"Heat stress risk unavailable: only {len(raw_heat_obs)}/{MIN_VALID_HEAT_PARAMS} required heat parameters present"
                + (f" (missing: {', '.join(missing_params)})" if missing_params else "")
            )

    if not (air_valid and heat_valid):
        missing_reasons.append(
            "CSI unavailable: requires both valid Air Pollution Risk and Heat Stress Risk"
        )

    if air_valid and heat_valid:
        return "sufficient", []
    if air_valid or heat_valid:
        return "partial", missing_reasons
    return "insufficient_data", missing_reasons


def _build_empty_cell(h3_cell: str, resolution: int, reason: str) -> Dict[str, Any]:
    """Return an honest insufficient-data cell entry with no fabricated values."""
    centre_lat, centre_lng = cell_to_latlng(h3_cell)
    return {
        "h3_cell": h3_cell,
        "resolution": resolution,
        "centre_lat": centre_lat,
        "centre_lng": centre_lng,
        "parameters": {},
        "air_pollution_risk": None,
        "heat_stress_risk": None,
        "compound_stress": None,
        "polygon": cell_to_geojson(h3_cell),
        "readiness_status": "insufficient_data",
        "sources": [],
        "missing_reasons": [reason],
        "newest_ts": None,
        "data_quality": {
            "total_observations": 0,
            "parameters": [],
            "has_data": False,
        },
    }


def build_cell_risk_data(
    session: Session,
    resolution: int = DEFAULT_RESOLUTION,
    hours_back: Optional[int] = 24,
    center_lat: Optional[float] = None,
    center_lng: Optional[float] = None,
    radius_km: Optional[float] = None,
    snapshot_only: bool = False,
) -> Dict[str, Dict[str, Any]]:
    """Compute per-cell aggregated data plus risk results."""
    agg = aggregate_observations(
        session,
        resolution=resolution,
        hours_back=None if snapshot_only else hours_back,
        center_lat=center_lat,
        center_lng=center_lng,
        radius_km=radius_km,
        snapshot_only=snapshot_only,
    )

    cells: Dict[str, Dict[str, Any]] = {}

    for h3_cell, param_aggs in agg.items():
        centre_lat, centre_lng = cell_to_latlng(h3_cell)

        parameters: Dict[str, Dict] = {}
        newest_timestamps: List[str] = []
        for param_name, cell_agg in param_aggs.items():
            d = cell_agg.to_dict()
            parameters[param_name] = d
            if d.get("newest_ts"):
                newest_timestamps.append(d["newest_ts"])

        air_obs: Dict[str, Dict] = {
            param_name: d
            for param_name, d in parameters.items()
            if _param_key(param_name) in AIR_POLLUTANT_PARAMS
        }
        air_risk = calculate_air_pollution_risk(air_obs) if air_obs else None
        if air_risk is not None and air_risk["overall_score"] is None:
            air_risk = None

        heat_obs: Dict[str, Dict] = {
            param_name: d
            for param_name, d in parameters.items()
            if _param_key(param_name) in HEAT_PARAMS
        }
        raw_heat_result = calculate_heat_stress_risk(heat_obs) if heat_obs else None
        heat_risk = (
            raw_heat_result
            if raw_heat_result is not None and raw_heat_result["overall_score"] is not None
            else None
        )

        csi = None
        if air_risk is not None and heat_risk is not None:
            csi = calculate_csi(air_risk, heat_risk)

        readiness_status, missing_reasons = _assess_cell_readiness(
            air_risk=air_risk,
            heat_risk=heat_risk,
            raw_heat_obs=heat_obs,
            raw_air_obs=air_obs,
        )
        sources = _extract_cell_sources(parameters)
        newest_ts = max(newest_timestamps) if newest_timestamps else None

        polygon = cell_to_geojson(h3_cell)
        data_quality = {
            "total_observations": sum(int(d.get("count", 0)) for d in parameters.values()),
            "parameters": sorted(parameters.keys()),
            "has_data": len(parameters) > 0,
        }

        cells[h3_cell] = {
            "h3_cell": h3_cell,
            "resolution": resolution,
            "centre_lat": centre_lat,
            "centre_lng": centre_lng,
            "parameters": parameters,
            "air_pollution_risk": air_risk,
            "heat_stress_risk": heat_risk,
            "compound_stress": csi,
            "polygon": polygon,
            "readiness_status": readiness_status,
            "sources": sources,
            "missing_reasons": missing_reasons,
            "newest_ts": newest_ts,
            "data_quality": data_quality,
        }

    return cells


def build_nearby_cell_risk_data(
    session: Session,
    latitude: float,
    longitude: float,
    resolution: int = DEFAULT_RESOLUTION,
    k_ring: int = 1,
    hours_back: Optional[int] = 24,
    snapshot_only: bool = False,
) -> Dict[str, Dict[str, Any]]:
    """Build H3 cell risk data for the location's cell and nearby k-ring neighbours.

    Uses PostGIS spatial filtering (ST_DWithin with GiST index) to load stored
    observations near the coordinates. Nearby H3 cells without observations are
    returned with ``readiness_status = 'insufficient_data'`` and clear
    ``missing_reasons`` — never fabricated as safe or zero.
    """
    center_cell = latlng_to_cell(latitude, longitude, resolution)
    neighbours = get_neighbours(center_cell, k_ring=k_ring) if k_ring > 0 else []
    target_cells = [center_cell] + [c for c in neighbours if c != center_cell]

    edge_km = cell_edge_length_km(resolution)
    radius_km = max(15.0, (k_ring + 2) * edge_km * 2.0)

    populated = build_cell_risk_data(
        session,
        resolution=resolution,
        hours_back=hours_back,
        center_lat=latitude,
        center_lng=longitude,
        radius_km=radius_km,
        snapshot_only=snapshot_only,
    )

    result: Dict[str, Dict[str, Any]] = {}
    for cell_id in target_cells:
        if cell_id in populated:
            result[cell_id] = populated[cell_id]
        else:
            result[cell_id] = _build_empty_cell(
                cell_id,
                resolution=resolution,
                reason="No environmental observations recorded in this H3 cell",
            )
    return result


__all__ = [
    "build_cell_risk_data",
    "build_nearby_cell_risk_data",
    "AIR_POLLUTANT_PARAMS",
    "HEAT_PARAMS",
]
