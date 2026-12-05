"""Versioned methodology registry for the Digital Twin simulation engine.

All configuration is centralized here and stored in genuinely immutable
structures (frozen dataclasses, MappingProxyType, tuples). The registry
version is ``dt-v1.0``.

Intervention coefficients and caps are prototype assumptions; they are
NOT scientifically calibrated.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Dict, Mapping, Optional, Sequence


class MethodologyVersion(str, Enum):
    """Methodology versions supported by the simulation engine."""

    DT_V1_0 = "dt-v1.0"


@dataclass(frozen=True, slots=True)
class InterventionCoefficient:
    """Single coefficient with bounds and metadata."""

    value: float
    unit: str
    min_intensity: float
    max_intensity: float
    description: str
    assumption: str
    limitation: str


@dataclass(frozen=True, slots=True)
class PollutantReductionCap:
    """Pollutant reduction cap with metadata."""

    max_fraction: float
    unit: str
    description: str


def _intervention_coefficient(
    value: float,
    unit: str,
    min_intensity: float,
    max_intensity: float,
    description: str,
    assumption: str,
    limitation: str,
) -> InterventionCoefficient:
    return InterventionCoefficient(
        value=value,
        unit=unit,
        min_intensity=min_intensity,
        max_intensity=max_intensity,
        description=description,
        assumption=assumption,
        limitation=limitation,
    )


def _local_traffic_share_coefficient(name: str, value: float, assumption: str, limitation: str) -> InterventionCoefficient:
    return InterventionCoefficient(
        value=value,
        unit="fraction",
        min_intensity=0.0,
        max_intensity=0.8,
        description=f"Local traffic share of {name}",
        assumption=assumption,
        limitation=limitation,
    )


@dataclass(frozen=True, slots=True)
class MethodologyConfig:
    """Complete immutable methodology configuration for dt-v1.0."""

    version: MethodologyVersion = MethodologyVersion.DT_V1_0
    calibration_status: str = "prototype_uncalibrated"
    scientific_status: str = "screening_heuristic_not_validated"
    calibrated_for_city: Optional[str] = None

    tree_canopy: Mapping[str, InterventionCoefficient] = field(
        default_factory=lambda: MappingProxyType({
            "temp_reduction_per_pct": _intervention_coefficient(
                0.05, "°C/%", 0.0, 50.0,
                "Temperature reduction per percentage point of canopy increase",
                "Linear cooling effect up to 50% canopy; based on urban forestry literature",
                "Does not account for species, maturity, spatial arrangement, or irrigation",
            ),
            "pm25_reduction": _intervention_coefficient(
                0.0025, "fraction/%", 0.0, 50.0,
                "PM2.5 reduction fraction per percentage point of canopy increase",
                "Deposition and dispersion enhancement scales with canopy density",
                "Ignores leaf area index, seasonal leaf-off, pollutant chemistry",
            ),
            "pm10_reduction": _intervention_coefficient(
                0.0035, "fraction/%", 0.0, 50.0,
                "PM10 reduction fraction per percentage point of canopy increase",
                "Similar mechanism to PM2.5 but larger particles deposit more efficiently",
                "Coarse fraction dynamics differ",
            ),
            "no2_reduction": _intervention_coefficient(
                0.0015, "fraction/%", 0.0, 50.0,
                "NO2 reduction fraction per percentage point of canopy increase",
                "Vegetation uptake and canopy turbulence reduce near-surface NO2",
                "Ignores NOx-O3 photochemistry, canopy height effects",
            ),
        })
    )

    tree_canopy_caps: Mapping[str, PollutantReductionCap] = field(
        default_factory=lambda: MappingProxyType({
            "pm25": PollutantReductionCap(
                max_fraction=0.15, unit="fraction",
                description="Maximum PM2.5 reduction fraction at 50% intensity",
            ),
            "pm10": PollutantReductionCap(
                max_fraction=0.20, unit="fraction",
                description="Maximum PM10 reduction fraction at 50% intensity",
            ),
            "no2": PollutantReductionCap(
                max_fraction=0.10, unit="fraction",
                description="Maximum NO2 reduction fraction at 50% intensity",
            ),
        })
    )

    cool_pavement: Mapping[str, InterventionCoefficient] = field(
        default_factory=lambda: MappingProxyType({
            "temp_reduction_per_pct": _intervention_coefficient(
                0.025, "°C/%", 0.0, 100.0,
                "Temperature reduction per percentage point of cool pavement coverage",
                "Increased albedo reduces surface temperature linearly with coverage",
                "Ignores material degradation, maintenance, winter heating penalty",
            ),
        })
    )

    traffic_reduction: Mapping[str, InterventionCoefficient] = field(
        default_factory=lambda: MappingProxyType({
            "temp_reduction_per_pct": _intervention_coefficient(
                0.005, "°C/%", 0.0, 80.0,
                "Temperature reduction per percentage point of traffic reduction",
                "Reduced waste heat from vehicles lowers ambient temperature",
                "Very small effect; ignores congestion dynamics, fleet composition",
            ),
            "local_traffic_share": MappingProxyType({
                "no2": _local_traffic_share_coefficient(
                    "NO2", 0.60,
                    "Based on urban source apportionment studies",
                    "Varies by city, season, fleet",
                ),
                "co": _local_traffic_share_coefficient(
                    "CO", 0.65,
                    "CO primarily from incomplete combustion",
                    "Assumes similar fleet mix",
                ),
                "pm25": _local_traffic_share_coefficient(
                    "PM2.5", 0.30,
                    "Exhaust + non-exhaust (brake/tire wear)",
                    "Non-exhaust fraction may not scale with volume",
                ),
                "pm10": _local_traffic_share_coefficient(
                    "PM10", 0.25,
                    "Coarser fraction from resuspension",
                    "Resuspension depends on vehicle weight/speed, not just volume",
                ),
            }),
        })
    )

    combined_thermal_cap_celsius: float = -4.5
    combined_cap_description: str = (
        "Maximum combined cooling from tree_canopy + cool_pavement + traffic_reduction. "
        "Thermal effects are additive (sum of negative deltas) before cap is applied."
    )

    assumptions: Sequence[str] = (
        "All coefficients are prototype screening assumptions, not calibrated for any city.",
        "Linear scaling with validated_intensity within defined bounds.",
        "Interventions act independently; no synergistic/antagonistic interactions modeled.",
        "Steady-state equilibrium assumed; transient dynamics ignored.",
        "Spatial homogeneity within H3 cell (resolution 7 ≈ 12 km²).",
        "No feedback loops (e.g., cooler temps → less AC → less waste heat).",
    )
    limitations: Sequence[str] = (
        "Not validated against measured intervention outcomes.",
        "Does not represent Bengaluru-specific conditions (calibrated_for_city = null).",
        "Pollutant reductions assume linear scaling; real chemistry is non-linear.",
        "Thermal cap is arbitrary screening threshold, not physical limit.",
        "Ignores spatial heterogeneity, land use, building morphology.",
        "No uncertainty quantification; single deterministic output per run.",
    )


# Singleton registry — MappingProxyType for immutability.
_METHODOLOGY_REGISTRY: Mapping[MethodologyVersion, MethodologyConfig] = MappingProxyType({
    MethodologyVersion.DT_V1_0: MethodologyConfig(),
})


def get_methodology(version: MethodologyVersion = MethodologyVersion.DT_V1_0) -> MethodologyConfig:
    """Retrieve immutable methodology configuration."""
    return _METHODOLOGY_REGISTRY[version]


def list_methodologies() -> tuple[MethodologyVersion, ...]:
    """Return the available methodology versions."""
    return tuple(_METHODOLOGY_REGISTRY.keys())


__all__ = [
    "MethodologyVersion",
    "InterventionCoefficient",
    "PollutantReductionCap",
    "MethodologyConfig",
    "get_methodology",
    "list_methodologies",
]
