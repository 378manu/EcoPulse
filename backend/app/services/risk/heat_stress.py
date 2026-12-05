"""Heat stress risk calculation.

Uses a documented prototype method (not the Heat Index or WBGT):

For each H3 cell, collect valid (non-missing) measurements for the heat
parameters: ``temperature`` (°C), ``relative_humidity`` (%),
``apparent_temperature`` (°C), ``wind_speed`` (m/s).

A parameter flags heat stress if its value exceeds the documented
stress threshold:
- temperature > 35.0 °C
- apparent_temperature > 35.0 °C
- relative_humidity > 80.0 % (extreme humidity is associated with heat stress)
- wind_speed: no threshold (wind generally reduces heat stress)

Heat Stress Risk score (0-100) = 100 × (stress-flagging parameter count
/ total available heat parameter count).

Data requirements: at least MIN_VALID_HEAT_PARAMS (3) valid heat
parameters are required for a non-None score. Missing parameters are
reported (missing_count) and are never treated as zero.

Output includes the individual measurements (value, unit, timestamp)
and the calculation details (thresholds, flags, formula).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

_RISK_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "risk_thresholds.json"


def _load_heat_config() -> dict:
    with _RISK_CONFIG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)["heat_stress"]


_HEAT_CFG = _load_heat_config()

# Heat parameters and their stress thresholds (loaded from config).
# A parameter flags heat stress if measured_value > threshold.
HEAT_PARAMETERS = _HEAT_CFG["parameters"]

# Minimum number of valid heat parameters required for a non-None score.
MIN_VALID_HEAT_PARAMS = int(_HEAT_CFG["min_valid_params"])

# Name normalization mapping (observation param_name -> internal key).
PARAM_MAP = {
    "temperature": "temperature",
    "relative_humidity": "relative_humidity",
    "relative_humidity_pct": "relative_humidity",
    "apparent_temperature": "apparent_temperature",
    "apparent_temperature_c": "apparent_temperature",
    "wind_speed": "wind_speed",
}


def normalize_param(param: str) -> str:
    return PARAM_MAP.get(param.lower().strip(), param.lower().strip())


@dataclass
class HeatMeasurement:
    parameter: str
    value: float
    unit: str
    timestamp: Optional[str] = None
    obs_id: Optional[str] = None


@dataclass
class HeatStressResult:
    overall_score: Optional[float]
    per_parameter: Dict[str, Dict]
    missing_params: List[str]
    measurement_count: int
    valid_param_count: int
    methodology: str


def calculate_heat_stress_risk(
    observations: Dict[str, Dict],  # {param_name: {value, unit, ts, ...}}
) -> Dict:
    """Calculate heat stress risk from aggregated observations for one cell.

    Args:
        observations: Dict mapping parameter_name -> aggregation dict,
                      each with 'mean' (or 'value') and 'unit'.

    Returns:
        Dict with overall_score (0-100 or None), per_parameter details,
        missing_params list, measurement_count, valid_param_count,
        methodology description.
    """
    heat_params: Dict[str, Dict] = {}
    missing_params: List[str] = []

    # Collect valid heat parameters.
    for param_name in observations:
        norm = normalize_param(param_name)
        if norm not in HEAT_PARAMETERS:
            continue
        agg = observations[param_name]
        value = agg.get("mean", agg.get("value"))
        if value is None:
            continue
        try:
            value = float(value)
        except (TypeError, ValueError):
            continue
        unit = agg.get("unit", HEAT_PARAMETERS[norm]["unit"])
        heat_params[norm] = {
            "value": value,
            "unit": unit,
            "spec": HEAT_PARAMETERS[norm],
        }

    # Determine which expected heat parameters are missing.
    expected = set(HEAT_PARAMETERS.keys())
    missing_params = sorted(expected - set(heat_params.keys()))

    # Count stress flags.
    valid_count = len(heat_params)
    stress_count = 0
    per_param_details: Dict[str, Dict] = {}

    for param, data in heat_params.items():
        spec = data["spec"]
        value = data["value"]
        flags = spec["stress_flag"] and (spec["threshold"] is not None and value > spec["threshold"])
        per_param_details[param] = {
            "parameter": param,
            "value": round(value, 4),
            "unit": data["unit"],
            "stress_threshold": spec["threshold"],
            "stress_flag": bool(flags),
        }
        if flags:
            stress_count += 1

    # Compute score.
    if valid_count < MIN_VALID_HEAT_PARAMS:
        overall_score = None
    else:
        overall_score = round(100.0 * stress_count / valid_count, 2)

    # Total observation count (sum of counts across all input observations).
    total_obs = 0
    for agg in observations.values():
        cnt = agg.get("count")
        if cnt is not None:
            total_obs += int(cnt)

    methodology = (
        "Heat Stress Risk (prototype method). "
        f"Parameters: {list(HEAT_PARAMETERS.keys())}. "
        f"Stress thresholds: temperature > 35°C, apparent_temperature > 35°C, "
        f"relative_humidity > 80%. "
        f"Score = 100 × (stress-flagging params / available heat params). "
        f"Minimum {MIN_VALID_HEAT_PARAMS} valid parameters required; "
        f"missing parameters are NOT counted as zero."
    )

    return {
        "overall_score": overall_score,
        "per_parameter": per_param_details,
        "missing_params": missing_params,
        "observation_count": total_obs,
        "valid_param_count": valid_count,
        "methodology": methodology,
    }


__all__ = [
    "calculate_heat_stress_risk",
    "HEAT_PARAMETERS",
    "MIN_VALID_HEAT_PARAMS",
    "normalize_param",
]