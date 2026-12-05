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

from typing import Dict, Optional

# Weights for the two components.
AIR_WEIGHT = 0.5
HEAT_WEIGHT = 0.5

# CSI category thresholds: (upper_bound, category)
CSI_CATEGORIES = [
    (20.0, "Low"),
    (40.0, "Moderate"),
    (60.0, "Elevated"),
    (80.0, "High"),
    (100.0, "Very High"),
]


def categorize_csi(score: Optional[float]) -> str:
    """Return the CSI risk category for a 0-100 score."""
    if score is None:
        return "N/A"
    if score <= 20.0:
        return "Low"
    if score <= 40.0:
        return "Moderate"
    if score <= 60.0:
        return "Elevated"
    if score <= 80.0:
        return "High"
    return "Very High"


def calculate_csi(
    air_pollution_risk: Dict,
    heat_stress_risk: Dict,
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
            "formula": "CSI = 0.5 × Air Pollution Risk + 0.5 × Heat Stress Risk",
            "methodology": (
                "Compound Stress Index is only computable when both the "
                "Air Pollution Risk and Heat Stress Risk components are valid. "
                "Missing data is never replaced with zero."
            ),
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
        "formula": "CSI = 0.5 × Air Pollution Risk + 0.5 × Heat Stress Risk",
        "methodology": (
            "Compound Stress Index (prototype). "
            f"CSI = 0.5 × Air Pollution Risk ({air_score}) "
            f"+ 0.5 × Heat Stress Risk ({heat_score}). "
            "This is a prototype index, not an official government or medical score."
        ),
        "valid": True,
    }


__all__ = [
    "calculate_csi",
    "categorize_csi",
    "AIR_WEIGHT",
    "HEAT_WEIGHT",
]