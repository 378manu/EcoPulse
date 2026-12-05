"""Environmental risk calculation package.

Modules:
- pollution_risk: Air Pollution Risk (CPCB / WHO thresholds)
- heat_stress: Heat Stress Risk (documented proxy method)
- compound_stress: Compound Stress Index (prototype)
- hotspot_detection: Hotspot detection with data-quality gates
"""

from .pollution_risk import (
    CPCB_THRESHOLDS_24H,
    WHO_THRESHOLDS_24H,
    calculate_air_pollution_risk,
    calculate_pollutant_score,
)
from .heat_stress import (
    HEAT_PARAMETERS,
    MIN_VALID_HEAT_PARAMS,
    calculate_heat_stress_risk,
)
from .compound_stress import calculate_csi, categorize_csi
from .hotspot_detection import detect_hotspots

__all__ = [
    "CPCB_THRESHOLDS_24H",
    "WHO_THRESHOLDS_24H",
    "calculate_air_pollution_risk",
    "calculate_pollutant_score",
    "HEAT_PARAMETERS",
    "MIN_VALID_HEAT_PARAMS",
    "calculate_heat_stress_risk",
    "calculate_csi",
    "categorize_csi",
    "detect_hotspots",
]