"""Cell-level service: aggregate observations by H3 cell and compute
per-cell air pollution risk, heat stress risk, and the compound stress
index (CSI) for each cell.

All computations reuse the standalone service modules; this module only
orchestrates them per cell and adds cell-level metadata (centre
coordinates, GeoJSON polygon, freshness, provenance).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from .h3_service import (
    DEFAULT_RESOLUTION,
    cell_to_geojson,
)
from ..aggregation import aggregate_observations
from ..risk.pollution_risk import (
    PARAM_MAP,
    calculate_air_pollution_risk,
)
from ..risk.heat_stress import (
    HEAT_PARAMETERS,
    calculate_heat_stress_risk,
)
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
    key = str(name).lower().strip()
    return key


def build_cell_risk_data(
    session: Session,
    resolution: int = DEFAULT_RESOLUTION,
    hours_back: Optional[int] = 24,
) -> Dict[str, Dict[str, Any]]:
    """Compute per-cell aggregated data plus risk results.

    Args:
        session: SQLAlchemy session.
        resolution: H3 resolution.
        hours_back: Time window filter (None = all).

    Returns:
        Dict mapping h3_cell -> {
            "h3_cell": str,
            "resolution": int,
            "centre_lat": float,
            "centre_lng": float,
            "parameters": {param_name: agg_dict},
            "air_pollution_risk": dict | None,
            "heat_stress_risk": dict | None,
            "compound_stress": dict | None,
            "polygon": geojson dict,
            "data_quality": {...},
        }
    """
    agg = aggregate_observations(session, resolution=resolution, hours_back=hours_back)

    cells: Dict[str, Dict[str, Any]] = {}

    for h3_cell, param_aggs in agg.items():
        # Cell centre coordinates.
        from .h3_service import cell_to_latlng

        centre_lat, centre_lng = cell_to_latlng(h3_cell)

        # Build parameter -> aggregation dict map.
        parameters: Dict[str, Dict] = {}
        for param_name, cell_agg in param_aggs.items():
            d = cell_agg.to_dict()
            parameters[param_name] = d

        # Air pollution observations: only pollutants in the risk parameter set.
        air_obs: Dict[str, Dict] = {}
        for param_name, d in parameters.items():
            if _param_key(param_name) in AIR_POLLUTANT_PARAMS:
                air_obs[param_name] = d

        air_risk = calculate_air_pollution_risk(air_obs) if air_obs else None
        if air_risk is not None and air_risk["overall_score"] is None:
            air_risk = None

        # Heat stress observations: only heat parameters.
        heat_obs: Dict[str, Dict] = {}
        for param_name, d in parameters.items():
            if _param_key(param_name) in HEAT_PARAMS:
                heat_obs[param_name] = d

        heat_risk = calculate_heat_stress_risk(heat_obs) if heat_obs else None
        if heat_risk is not None and heat_risk["overall_score"] is None:
            heat_risk = None

        # Compound stress index: only when both components are valid.
        csi = None
        if air_risk is not None and heat_risk is not None:
            csi = calculate_csi(air_risk, heat_risk)

        # Polygon (GeoJSON feature) for the cell.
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
            "data_quality": data_quality,
        }

    return cells


__all__ = [
    "build_cell_risk_data",
    "AIR_POLLUTANT_PARAMS",
    "HEAT_PARAMS",
]
