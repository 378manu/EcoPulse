"""Air pollution risk calculation.

Implements air pollution risk scoring based on documented thresholds:
- CPCB NAAQS (India) 24-hour and annual standards
- WHO 2021 Air Quality Guidelines (interim targets)

Risk score 0-100 per pollutant, then aggregated using a maximum
(or specified) approach to reflect the most harmful pollutant present.

Parameters handled: PM2.5, PM10, NO2, SO2, CO, O3.

Missing measurements do NOT count as zero — they are omitted from the
component average. If no valid pollutant measurements exist, the
overall score is None and missing_count reflects the gap.

Output includes:
- overall_score: float or None
- per_parameter: dict with individual scores and details
- highest_contributor: name of pollutant driving the score
- missing_count: number of expected pollutants not observed
- methodology: description of thresholds and calculation
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

_RISK_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "risk_thresholds.json"


def _load_air_config() -> dict:
    with _RISK_CONFIG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)["air_pollution"]


_AIR_CFG = _load_air_config()

# CPCB NAAQS 24-hour standards (µg/m³) - loaded from config
CPCB_THRESHOLDS_24H: Dict[str, float] = {
    k: float(v) for k, v in _AIR_CFG["cpcb_thresholds_24h"].items()
}

# WHO 2021 AQG 24-hour interim targets (µg/m³) - loaded from config
WHO_THRESHOLDS_24H: Dict[str, float] = {
    k: float(v) for k, v in _AIR_CFG["who_thresholds_24h"].items()
}

# Pollutant name normalization mapping (observation param_name -> internal key)
PARAM_MAP = {
    "pm25": "pm25",
    "pm2_5": "pm25",
    "pm2.5": "pm25",
    "pm10": "pm10",
    "no2": "no2",
    "no_2": "no2",
    "nitrogen_dioxide": "no2",
    "so2": "so2",
    "so_2": "so2",
    "sulfur_dioxide": "so2",
    "co": "co",
    "carbon_monoxide": "co",
    "o3": "o3",
    "o_3": "o3",
    "ozone": "o3",
}


def normalize_param(param: str) -> str:
    """Normalize parameter name to internal key."""
    key = param.lower().strip().replace(" ", "_").replace(".", "_")
    return PARAM_MAP.get(key, key)


@dataclass
class PollutantRiskComponent:
    """Individual pollutant risk contribution."""
    parameter: str
    measured_value: float
    unit: str
    threshold: float
    threshold_source: str  # "CPCB" or "WHO"
    score_0_100: float
    exceeded: bool


def calculate_pollutant_score(
    measured_value: float,
    threshold: float,
    method: str = "linear",
) -> float:
    """Calculate 0-100 risk score for a single pollutant.

    Methods:
    - "linear": score = min(100, (value / threshold) * 100)
    - "log": logarithmic scaling (more realistic for health impacts)
    """
    if measured_value <= 0:
        return 0.0

    if method == "linear":
        return min(100.0, (measured_value / threshold) * 100.0)
    elif method == "log":
        # Log scale: 50% threshold = ~30, 100% = 50, 200% = ~70, 1000% = ~100
        import math
        ratio = measured_value / threshold
        if ratio <= 0:
            return 0.0
        score = 50.0 * math.log10(ratio + 1) / math.log10(2.0)
        return min(100.0, max(0.0, score))
    else:
        return min(100.0, (measured_value / threshold) * 100.0)


def calculate_air_pollution_risk(
    observations: Dict[str, Dict],  # {param_name: {value, unit, ts, etc.}}
    threshold_set: str = "CPCB",
    scoring_method: str = "linear",
) -> Dict:
    """Calculate overall air pollution risk from aggregated observations.

    Args:
        observations: Dict mapping parameter_name -> aggregation dict
                      (must contain 'mean', 'unit', 'count' at minimum).
        threshold_set: "CPCB" (Indian NAAQS) or "WHO" (WHO 2021 AQG).
        scoring_method: "linear" or "log".

    Returns:
        Dict with:
        - overall_score: float or None if no valid data
        - per_parameter: dict of PollutantRiskComponent details
        - highest_contributor: param name or None
        - missing_count: int
        - methodology: description string
    """
    if threshold_set.upper() == "WHO":
        thresholds = WHO_THRESHOLDS_24H
        src_label = "WHO 2021 AQG (interim target-1, 24-hour)"
    else:
        thresholds = CPCB_THRESHOLDS_24H
        src_label = "CPCB NAAQS (India, 24-hour standard)"

    expected_pollutants = set(thresholds.keys())
    present_pollutants = set()
    components: Dict[str, PollutantRiskComponent] = {}

    for param_name, agg in observations.items():
        norm = normalize_param(param_name)
        if norm not in thresholds:
            continue

        # Use mean as representative value.
        mean_val = agg.get("mean")
        if mean_val is None:
            continue

        unit = agg.get("unit", "µg/m³")
        # Handle unit conversion if needed (e.g., CO in mg/m³ -> µg/m³)
        if unit == "mg/m³" and norm == "co":
            mean_val = mean_val * 1000.0
            unit = "µg/m³"

        threshold = thresholds[norm]
        score = calculate_pollutant_score(mean_val, threshold, scoring_method)
        exceeded = mean_val > threshold

        comp = PollutantRiskComponent(
            parameter=norm,
            measured_value=mean_val,
            unit=unit,
            threshold=threshold,
            threshold_source=src_label,
            score_0_100=score,
            exceeded=exceeded,
        )
        components[norm] = comp
        present_pollutants.add(norm)

    # Determine overall score: maximum of component scores (most harmful dominates).
    # Alternative: weighted average, but max is more protective for health.
    scores = [c.score_0_100 for c in components.values()]
    overall = max(scores) if scores else None
    highest = max(components.items(), key=lambda x: x[1].score_0_100)[0] if components else None
    missing = len(expected_pollutants - present_pollutants)

    # Build methodology string.
    methodology = (
        f"Air Pollution Risk Index (prototype). "
        f"Thresholds: {src_label}. "
        f"Per-pollutant score = min(100, (measured / threshold) * 100) "
        f"using {scoring_method} scaling. "
        f"Overall = maximum component score (most harmful pollutant dominates). "
        f"Missing pollutants are NOT counted as zero; they increment missing_count."
    )

    return {
        "overall_score": overall,
        "per_parameter": {
            k: {
                "parameter": v.parameter,
                "measured_value": v.measured_value,
                "unit": v.unit,
                "threshold": v.threshold,
                "threshold_source": v.threshold_source,
                "score_0_100": round(v.score_0_100, 2),
                "exceeded": v.exceeded,
            }
            for k, v in components.items()
        },
        "highest_contributor": highest,
        "missing_count": missing,
        "observation_count": sum(
            int(agg.get("count", 0)) for agg in observations.values()
        ),
        "methodology": methodology,
    }


__all__ = [
    "calculate_air_pollution_risk",
    "calculate_pollutant_score",
    "normalize_param",
    "CPCB_THRESHOLDS_24H",
    "WHO_THRESHOLDS_24H",
]