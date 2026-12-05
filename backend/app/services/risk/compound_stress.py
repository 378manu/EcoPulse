"""Compound Stress Index (CSI).

CSI = 0.5 × Air Pollution Risk + 0.5 × Heat Stress Risk.

The CSI is a prototype index (NOT an official government or medical score).
It is calculated only when BOTH components are valid (both have non-None
scores). Missing data in either component makes the CSI unavailable —
missing data is never replaced with zero.

Categories (applied to the 0-100 CSI score):
- 0-20: Low
- 20-40: Moderate
- 40-60: Elevated
- 60-80: High
- 80-100: Very High

Returns component scores, weights (0.5/0.5), the formula, and the
classification category.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

_RISK_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "risk_thresholds.json"


def _load_csi_config() -> dict:
    with _RISK_CONFIG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)["csi"]


_CSI_CFG = _load_csi_config()

# Weights and metadata loaded from config.
AIR_WEIGHT: float = float(_CSI_CFG["air_weight"])
HEAT_WEIGHT: float = float(_CSI_CFG["heat_weight"])
METHODOLOGY_VERSION: str = str(_CSI_CFG["methodology_version"])
CSI_LABEL: str = str(_CSI_CFG["label"])

# CSI category thresholds: (upper_bound, category)
CSI_CATEGORIES = [(float(bound), str(cat)) for bound, cat in _CSI_CFG["categories"]]


def categorize_csi(score: Optional[float]) -> str:
    """Return the CSI risk category for a 0-100 score."""
    if score is None:
        return "N/A"
    for upper_bound, category in CSI_CATEGORIES:
        if score <= upper_bound:
            return category
    return CSI_CATEGORIES[-1][1]


def calculate_csi(
    air_pollution_risk: Optional[Dict],
    heat_stress_risk: Optional[Dict],
) -> Dict:
    """Calculate the Compound Stress Index from component risk dicts.

    Args:
        air_pollution_risk: Dict from calculate_air_pollution_risk
        heat_stress_risk: Dict from calculate_heat_stress_risk

    Returns:
        Dict with:
        - csi: float or None
        - air_component: float or None
        - heat_component: float or None
        - category: string or None
        - formula: string
        - methodology: description
        - methodology_version: string (e.g. "csi-prototype-v1")
        - label: prototype disclaimer label
        - valid: bool (True only if both components valid)
    """
    air_score = air_pollution_risk.get("overall_score") if air_pollution_risk else None
    heat_score = heat_stress_risk.get("overall_score") if heat_stress_risk else None

    valid = air_score is not None and heat_score is not None

    if not valid:
        return {
            "csi": None,
            "air_component": air_score,
            "heat_component": heat_score,
            "category": None,
            "formula": f"CSI = {AIR_WEIGHT} × Air Pollution Risk + {HEAT_WEIGHT} × Heat Stress Risk",
            "methodology": (
                "Compound Stress Index is only computable when both the "
                "Air Pollution Risk and Heat Stress Risk components are valid. "
                "Missing data is never replaced with zero."
            ),
            "methodology_version": METHODOLOGY_VERSION,
            "label": CSI_LABEL,
            "valid": False,
        }

    csi = AIR_WEIGHT * air_score + HEAT_WEIGHT * heat_score
    # Clamp to 0-100 (shouldn't happen if components are 0-100).
    csi = max(0.0, min(100.0, csi))
    csi = round(csi, 2)

    return {
        "csi": csi,
        "air_component": round(air_score, 2),
        "heat_component": round(heat_score, 2),
        "category": categorize_csi(csi),
        "formula": f"CSI = {AIR_WEIGHT} × Air Pollution Risk + {HEAT_WEIGHT} × Heat Stress Risk",
        "methodology": (
            "Compound Stress Index (prototype). "
            f"CSI = {AIR_WEIGHT} × Air Pollution Risk ({air_score}) "
            f"+ {HEAT_WEIGHT} × Heat Stress Risk ({heat_score}). "
            f"{CSI_LABEL}"
        ),
        "methodology_version": METHODOLOGY_VERSION,
        "label": CSI_LABEL,
        "valid": True,
    }


__all__ = [
    "calculate_csi",
    "categorize_csi",
    "AIR_WEIGHT",
    "HEAT_WEIGHT",
    "METHODOLOGY_VERSION",
    "CSI_LABEL",
]