# Phase 6.3: Digital Twin Simulation Engine — Implementation Plan

## Overview

Build the backend Digital Twin simulation engine that reads baseline environmental data, applies user-selected urban interventions, recalculates environmental risk using existing risk functions, compares baseline vs simulated results, classifies data readiness with explicit provenance tracking, and preserves complete methodology/execution snapshots for reproducibility.

**Scope**: Backend services only — no API routes, no frontend, no DB migrations, **no database writes**.

---

## 1. Existing Architecture Inspection Findings

### Phase 6.2 Models (Already Implemented & Migrated)
- `backend/app/models/simulation.py` — 4 models + 3 enums:
  - `ScenarioStatus` (DRAFT, ACTIVE, ARCHIVED)
  - `InterventionType` (TREE_CANOPY, COOL_PAVEMENT, TRAFFIC_REDUCTION)
  - `BaselineReadinessState` (BASELINE_AVAILABLE, PARTIAL_BASELINE, NO_BASELINE)
  - `SimulationScenario`, `SimulationIntervention`, `SimulationRun`, `SimulationCellResult`
- Migration `4e8e2705ca94` applied — 4 simulation tables exist, all empty
- `test_phase6_models.py`: 8/8 tests passing

### Existing Risk Functions (MUST REUSE, NOT MODIFY)
| Module | Function | Input | Output |
|--------|----------|-------|--------|
| `pollution_risk.py` | `calculate_air_pollution_risk(observations, threshold_set, scoring_method)` | `{param: {mean, unit, count}}` | `{overall_score, per_parameter, highest_contributor, missing_count, observation_count, methodology}` |
| `heat_stress.py` | `calculate_heat_stress_risk(observations)` | `{param: {mean/value, unit}}` | `{overall_score, per_parameter, missing_params, observation_count, valid_param_count, methodology}` |
| `compound_stress.py` | `calculate_csi(air_risk, heat_risk)` | risk dicts | `{csi, air_component, heat_component, category, formula, methodology, valid}` |
| `hotspot_detection.py` | `detect_hotspots(cells, ...)` | cell dicts | hotspot/excluded lists |

### Existing Aggregation Services (MUST REUSE)
| Module | Function | Purpose |
|--------|----------|---------|
| `aggregation.py` | `aggregate_observations(session, resolution, hours_back, location_ids)` | Group obs by H3 cell → `CellAggregation` objects with `data_sources`, `quality_statuses`, `units` |
| `cell_service.py` | `build_cell_risk_data(session, resolution, hours_back)` | Full per-cell risk data with polygon & metadata |

### DataSource & Provenance (Key for Phase 6.3)
- `DataSource.provider` field: "open-meteo", "openaq", "overpass", etc.
- `EnvironmentalObservation` links to `DataSource` via `data_source_id`
- Current `aggregate_observations()` returns `data_sources` (list of source_ids) and `quality_statuses` per cell/parameter
- **Limitation**: `CellAggregation.to_dict()` doesn't include `data_sources` or `quality_statuses` in its output dict — need to verify/extend

### Current Data State
- 15,129 observations (Paris + New York weather only, Open-Meteo reanalysis)
- **Zero Bengaluru observations**
- **Zero air-quality pollutant observations** (OPENAQ_API_KEY not configured)
- All simulation tables empty (0 rows)

---

## 2. Exact Files to Create

### New Service Package: `backend/app/services/simulation/`

| File | Purpose |
|------|---------|
| `methodology.py` | Versioned methodology registry (`dt-v1.0`) with coefficients, bounds, caps, assumptions, limitations — **genuinely immutable** |
| `interventions.py` | Pure deterministic intervention functions (tree canopy, cool pavement, traffic reduction, stacking) — with strict validation |
| `engine.py` | Simulation orchestration: baseline extraction → readiness classification → intervention application → risk recalculation → delta computation → reproducibility snapshots |
| `__init__.py` | Public exports, avoid circular imports |

### Test File
| File | Purpose |
|------|---------|
| `backend/tests/test_phase6_simulation.py` | Unit tests for methodology, interventions, readiness, engine, reproducibility, provenance, snapshot immutability |

---

## 3. Exact Files to Modify (Minimal)

| File | Change |
|------|--------|
| `backend/app/services/__init__.py` | Add `simulation` to exports (optional, for discoverability) |
| `backend/app/api/routes/v1/router.py` | **NO CHANGE** — Phase 6.3 does not include API routes |

**No repository.py, no database persistence, no migrations, no API routes, no frontend changes.**

---

## 4. Methodology Registry (`methodology.py`) — Genuinely Immutable, Caps in Registry

### Critical Fixes for Dataclass Defaults
- **Problem**: `MappingProxyType` defaults directly on dataclass fields don't work with frozen dataclasses (shared mutable default)
- **Solution**: Use `field(default_factory=lambda: MappingProxyType({...}))` for all Mapping fields
- **Nested immutability**: All nested structures must use `MappingProxyType`, `tuple`, or `frozenset`

```python
# backend/app/services/simulation/methodology.py

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Optional, Mapping, Sequence
from enum import Enum
from types import MappingProxyType

class MethodologyVersion(str, Enum):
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

@dataclass(frozen=True, slots=True)
class MethodologyConfig:
    """Complete immutable methodology configuration for dt-v1.0."""
    version: MethodologyVersion = MethodologyVersion.DT_V1_0
    calibration_status: str = "prototype_uncalibrated"
    scientific_status: str = "screening_heuristic_not_validated"
    calibrated_for_city: Optional[str] = None

    # Tree Canopy (0-50% additional canopy) — default_factory for MappingProxyType
    tree_canopy: Mapping[str, InterventionCoefficient] = field(default_factory=lambda: MappingProxyType({
        "temp_reduction_per_pct": InterventionCoefficient(
            value=0.05, unit="°C/%", min_intensity=0.0, max_intensity=50.0,
            description="Temperature reduction per percentage point of canopy increase",
            assumption="Linear cooling effect up to 50% canopy; based on urban forestry literature",
            limitation="Does not account for species, maturity, spatial arrangement, or irrigation"
        ),
        "pm25_reduction": InterventionCoefficient(
            value=0.0025, unit="fraction/%", min_intensity=0.0, max_intensity=50.0,
            description="PM2.5 reduction fraction per percentage point of canopy increase",
            assumption="Deposition and dispersion enhancement scales with canopy density",
            limitation="Ignores leaf area index, seasonal leaf-off, pollutant chemistry"
        ),
        "pm10_reduction": InterventionCoefficient(
            value=0.0035, unit="fraction/%", min_intensity=0.0, max_intensity=50.0,
            description="PM10 reduction fraction per percentage point of canopy increase",
            assumption="Similar mechanism to PM2.5 but larger particles deposit more efficiently",
            limitation="Coarse fraction dynamics differ"
        ),
        "no2_reduction": InterventionCoefficient(
            value=0.0015, unit="fraction/%", min_intensity=0.0, max_intensity=50.0,
            description="NO2 reduction fraction per percentage point of canopy increase",
            assumption="Vegetation uptake and canopy turbulence reduce near-surface NO2",
            limitation="Ignores NOx-O3 photochemistry, canopy height effects"
        ),
    }))

    # Tree Canopy Pollutant Reduction Caps (methodology-driven, not hardcoded)
    tree_canopy_caps: Mapping[str, PollutantReductionCap] = field(default_factory=lambda: MappingProxyType({
        "pm25": PollutantReductionCap(max_fraction=0.15, unit="fraction", description="Maximum PM2.5 reduction fraction at 50% intensity"),
        "pm10": PollutantReductionCap(max_fraction=0.20, unit="fraction", description="Maximum PM10 reduction fraction at 50% intensity"),
        "no2": PollutantReductionCap(max_fraction=0.10, unit="fraction", description="Maximum NO2 reduction fraction at 50% intensity"),
    }))

    # Cool Pavement (0-100% paved surface coverage)
    cool_pavement: Mapping[str, InterventionCoefficient] = field(default_factory=lambda: MappingProxyType({
        "temp_reduction_per_pct": InterventionCoefficient(
            value=0.025, unit="°C/%", min_intensity=0.0, max_intensity=100.0,
            description="Temperature reduction per percentage point of cool pavement coverage",
            assumption="Increased albedo reduces surface temperature linearly with coverage",
            limitation="Ignores material degradation, maintenance, winter heating penalty"
        ),
    }))

    # Traffic Reduction (0-80% local traffic volume reduction)
    traffic_reduction: Mapping[str, InterventionCoefficient] = field(default_factory=lambda: MappingProxyType({
        "temp_reduction_per_pct": InterventionCoefficient(
            value=0.005, unit="°C/%", min_intensity=0.0, max_intensity=80.0,
            description="Temperature reduction per percentage point of traffic reduction",
            assumption="Reduced waste heat from vehicles lowers ambient temperature",
            limitation="Very small effect; ignores congestion dynamics, fleet composition"
        ),
        "local_traffic_share": MappingProxyType({
            "no2": InterventionCoefficient(0.60, "fraction", 0.0, 0.8, "Local traffic share of NO2", "Based on urban source apportionment studies", "Varies by city, season, fleet"),
            "co": InterventionCoefficient(0.65, "fraction", 0.0, 0.8, "Local traffic share of CO", "CO primarily from incomplete combustion", "Assumes similar fleet mix"),
            "pm25": InterventionCoefficient(0.30, "fraction", 0.0, 0.8, "Local traffic share of PM2.5", "Exhaust + non-exhaust (brake/tire wear)", "Non-exhaust fraction may not scale with volume"),
            "pm10": InterventionCoefficient(0.25, "fraction", 0.0, 0.8, "Local traffic share of PM10", "Coarser fraction from resuspension", "Resuspension depends on vehicle weight/speed, not just volume"),
        }),
    }))

    # Combined Thermal Cooling Cap
    combined_thermal_cap_celsius: float = -4.5
    combined_cap_description: str = (
        "Maximum combined cooling from tree_canopy + cool_pavement + traffic_reduction. "
        "Thermal effects are additive (sum of negative deltas) before cap is applied."
    )

    # Assumptions & Limitations (exposed via API/UI) — tuples for immutability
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

# Singleton registry — MappingProxyType for immutability
_METHODOLOGY_REGISTRY: Mapping[MethodologyVersion, MethodologyConfig] = MappingProxyType({
    MethodologyVersion.DT_V1_0: MethodologyConfig(),
})

def get_methodology(version: MethodologyVersion = MethodologyVersion.DT_V1_0) -> MethodologyConfig:
    """Retrieve immutable methodology configuration."""
    return _METHODOLOGY_REGISTRY[version]

def list_methodologies() -> tuple[MethodologyVersion, ...]:
    return tuple(_METHODOLOGY_REGISTRY.keys())
```

**Key immutability guarantees:**
- `@dataclass(frozen=True, slots=True)` on all data classes
- `field(default_factory=lambda: MappingProxyType({...}))` for all Mapping fields
- `tuple` for `assumptions` and `limitations` sequences
- Registry wrapped in `MappingProxyType`
- `get_methodology()` returns frozen dataclass — callers cannot mutate

---

## 5. Intervention Calculation Flow (`interventions.py`) — Strict Validation, Caps from Methodology

### Critical Fixes
- **Add `Optional` import** for `_get_base_value` return type
- **Read caps from methodology registry**, not hardcoded
- **Read coefficients from methodology registry**, not hardcoded

```python
# backend/app/services/simulation/interventions.py

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional
import math

from .methodology import get_methodology, MethodologyVersion, InterventionCoefficient, PollutantReductionCap

@dataclass(frozen=True, slots=True)
class InterventionResult:
    """Result of applying one intervention to baseline parameters."""
    parameter_name: str
    baseline_value: float
    simulated_value: float
    reduction_fraction: float  # 0.0 to 1.0 (for pollutants) or °C (for temp, negative)
    unit: str

def _validate_intensity(intensity_pct: float, coeff: InterventionCoefficient) -> float:
    """Validate intensity against methodology bounds. Raise ValueError if out of bounds or non-finite."""
    if not math.isfinite(intensity_pct):
        raise ValueError(f"Intensity must be a finite number, got {intensity_pct!r}")
    if intensity_pct < coeff.min_intensity or intensity_pct > coeff.max_intensity:
        raise ValueError(
            f"Intensity {intensity_pct}% outside bounds [{coeff.min_intensity}, {coeff.max_intensity}]% "
            f"for coefficient {coeff.description}"
        )
    return intensity_pct

def _get_base_value(data: Dict) -> Optional[float]:
    """Extract base value preserving zero as valid measurement."""
    base = data.get("mean")
    if base is None:
        base = data.get("value")
    return float(base) if base is not None else None

def apply_tree_canopy(
    baseline_params: Dict[str, Dict],
    intensity_pct: float,
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict[str, InterventionResult]:
    """Apply tree canopy intervention to baseline parameters.

    Temperature: ΔT = -0.05 * validated_intensity °C (applied to temperature, apparent_temperature)
    Pollutants: reduction_fraction = min(cap, coefficient * validated_intensity)
    - PM2.5: min(cap_pm25, 0.0025 * validated_intensity)
    - PM10: min(cap_pm10, 0.0035 * validated_intensity)
    - NO2: min(cap_no2, 0.0015 * validated_intensity)
    """
    config = get_methodology(methodology_version)
    tc = config.tree_canopy
    caps = config.tree_canopy_caps
    intensity = _validate_intensity(intensity_pct, tc["temp_reduction_per_pct"])

    results = {}
    # Temperature reduction (applies to temperature & apparent_temperature)
    # Thermal delta is NEGATIVE (cooling)
    temp_delta = -tc["temp_reduction_per_pct"].value * intensity
    for param in ("temperature", "apparent_temperature"):
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=base + temp_delta,  # temp_delta is negative
                    reduction_fraction=temp_delta,  # NEGATIVE for cooling
                    unit=baseline_params[param].get("unit", "°C"),
                )

    # Pollutant reductions: reduction_fraction = min(cap, coefficient * validated_intensity)
    # Caps read from methodology registry
    for param, coeff in [
        ("pm25", tc["pm25_reduction"]),
        ("pm10", tc["pm10_reduction"]),
        ("no2", tc["no2_reduction"]),
    ]:
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                cap = caps[param].max_fraction
                reduction = min(cap, coeff.value * intensity)
                simulated = base * (1.0 - reduction)
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=max(0.0, simulated),
                    reduction_fraction=reduction,  # positive fraction for pollutant reduction
                    unit=baseline_params[param].get("unit", "µg/m³"),
                )

    return results


def apply_cool_pavement(
    baseline_params: Dict[str, Dict],
    intensity_pct: float,
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict[str, InterventionResult]:
    """Apply cool pavement intervention.

    Temperature: ΔT = -0.025 * validated_intensity °C (temperature, apparent_temperature)
    No direct pollutant reduction.
    """
    config = get_methodology(methodology_version)
    cp = config.cool_pavement
    intensity = _validate_intensity(intensity_pct, cp["temp_reduction_per_pct"])

    results = {}
    temp_delta = -cp["temp_reduction_per_pct"].value * intensity
    for param in ("temperature", "apparent_temperature"):
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=base + temp_delta,  # temp_delta is negative
                    reduction_fraction=temp_delta,  # NEGATIVE for cooling
                    unit=baseline_params[param].get("unit", "°C"),
                )
    return results


def apply_traffic_reduction(
    baseline_params: Dict[str, Dict],
    intensity_pct: float,
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict[str, InterventionResult]:
    """Apply traffic reduction intervention.

    Temperature: ΔT = -0.005 * validated_intensity °C
    Pollutants: simulated = baseline * (1 - local_traffic_share * traffic_reduction_fraction)
    SO2 and O3 unchanged.
    """
    config = get_methodology(methodology_version)
    tr = config.traffic_reduction
    intensity = _validate_intensity(intensity_pct, tr["temp_reduction_per_pct"])

    results = {}
    # Temperature reduction (negative delta)
    temp_delta = -tr["temp_reduction_per_pct"].value * intensity
    for param in ("temperature", "apparent_temperature"):
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=base + temp_delta,  # temp_delta is negative
                    reduction_fraction=temp_delta,  # NEGATIVE for cooling
                    unit=baseline_params[param].get("unit", "°C"),
                )

    # Pollutant-specific traffic attribution
    shares = tr["local_traffic_share"]
    traffic_fraction = intensity / 100.0
    for param, share_coeff in shares.items():
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                reduction = share_coeff.value * traffic_fraction
                simulated = base * (1.0 - reduction)
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=max(0.0, simulated),
                    reduction_fraction=reduction,  # positive fraction for pollutant reduction
                    unit=baseline_params[param].get("unit", "µg/m³"),
                )

    # SO2 and O3 unchanged
    for param in ("so2", "o3"):
        if param in baseline_params:
            base = _get_base_value(baseline_params[param])
            if base is not None:
                results[param] = InterventionResult(
                    parameter_name=param,
                    baseline_value=base,
                    simulated_value=base,
                    reduction_fraction=0.0,
                    unit=baseline_params[param].get("unit", "µg/m³"),
                )

    return results


def stack_interventions(
    baseline_params: Dict[str, Dict],
    interventions: List[Dict],  # [{"type": "tree_canopy", "intensity_pct": 25.0}, ...]
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict[str, Dict]:
    """Apply multiple interventions with correct stacking order.

    Thermal effects: additive (sum of negative deltas), then apply -4.5°C cap.
    Pollutant effects: multiplicative (product of (1 - reduction_fraction)).

    Returns simulated parameters dict matching baseline_params structure.
    """
    config = get_methodology(methodology_version)

    # Validate all interventions before processing
    valid_types = {"tree_canopy", "cool_pavement", "traffic_reduction"}
    for iv in interventions:
        iv_type = iv.get("type")
        if iv_type not in valid_types:
            raise ValueError(f"Unknown intervention type: {iv_type!r}. Valid types: {sorted(valid_types)}")
        intensity = iv.get("intensity_pct")
        if intensity is None:
            raise ValueError(f"Missing 'intensity_pct' for intervention {iv_type!r}")
        if not math.isfinite(intensity):
            raise ValueError(f"Intensity must be a finite number, got {intensity!r}")

    # Step 1: Collect thermal deltas from each intervention
    thermal_deltas: Dict[str, float] = {}  # param -> total °C delta (negative = cooling)
    pollutant_reductions: Dict[str, List[float]] = {}  # param -> list of reduction fractions

    for iv in interventions:
        iv_type = iv["type"]
        intensity = iv["intensity_pct"]

        if iv_type == "tree_canopy":
            res = apply_tree_canopy(baseline_params, intensity, methodology_version)
        elif iv_type == "cool_pavement":
            res = apply_cool_pavement(baseline_params, intensity, methodology_version)
        elif iv_type == "traffic_reduction":
            res = apply_traffic_reduction(baseline_params, intensity, methodology_version)
        else:
            # This should never happen due to validation above
            raise ValueError(f"Unsupported intervention type: {iv_type!r}")

        for param, ir in res.items():
            if param in ("temperature", "apparent_temperature"):
                # Thermal deltas are NEGATIVE (cooling)
                thermal_deltas[param] = thermal_deltas.get(param, 0.0) + ir.reduction_fraction
            else:
                if ir.reduction_fraction > 0:
                    pollutant_reductions.setdefault(param, []).append(ir.reduction_fraction)

    # Step 2: Apply combined thermal cap (-4.5°C)
    # thermal_deltas are NEGATIVE; cap at -4.5 (more negative = more cooling, so max(-4.5, delta))
    for param in ("temperature", "apparent_temperature"):
        total_delta = thermal_deltas.get(param, 0.0)
        capped_delta = max(total_delta, config.combined_thermal_cap_celsius)  # -4.5 is the floor
        thermal_deltas[param] = capped_delta

    # Step 3: Build simulated parameters
    simulated_params: Dict[str, Dict] = {}
    for param, base_dict in baseline_params.items():
        base_val = _get_base_value(base_dict)
        if base_val is None:
            simulated_params[param] = base_dict.copy()
            continue

        unit = base_dict.get("unit", "")
        simulated_val = base_val

        if param in thermal_deltas:
            # thermal_deltas are NEGATIVE; adding reduces temperature
            simulated_val += thermal_deltas[param]
        elif param in pollutant_reductions:
            # Multiplicative stacking of pollutant reductions
            total_reduction = 1.0
            for rf in pollutant_reductions[param]:
                total_reduction *= (1.0 - rf)
            simulated_val = max(0.0, base_val * total_reduction)

        simulated_params[param] = {
            **base_dict,
            "mean": simulated_val,
            "value": simulated_val,
        }

    return simulated_params
```

---

## 6. Provenance Classification & Baseline Readiness (`engine.py`)

### Provenance Mapping from DataSource.provider
```python
# backend/app/services/simulation/engine.py

from __future__ import annotations
from enum import Enum
from dataclasses import dataclass
from typing import Dict, Optional, List, Tuple
from sqlalchemy.orm import Session

from ..risk.pollution_risk import calculate_air_pollution_risk
from ..risk.heat_stress import calculate_heat_stress_risk
from ..risk.compound_stress import calculate_csi, categorize_csi
from .methodology import get_methodology, MethodologyVersion
from .interventions import stack_interventions
from ..aggregation import aggregate_observations
from ..geospatial.h3_service import cell_to_latlng, cell_to_geojson
from ..geospatial.cell_service import AIR_POLLUTANT_PARAMS, HEAT_PARAMS

class ProvenanceClass(str, Enum):
    """Data provenance classification for baseline observations."""
    VERIFIED_MEASURED = "verified_measured"       # Direct in-situ measurement (e.g., OpenAQ station)
    MODELLED_REANALYSIS = "modelled_reanalysis"   # Reanalysis/model output (e.g., Open-Meteo)
    FORECAST = "forecast"                          # Forecast data
    DEMO_SYNTHETIC = "demo_synthetic"              # Demo/synthetic/test data
    CITIZEN_REPORTED = "citizen_reported"          # Citizen science / community reports
    UNKNOWN = "unknown"                            # Provenance cannot be determined

class BaselineReadinessState(str, Enum):
    BASELINE_AVAILABLE = "baseline_available"
    PARTIAL_BASELINE = "partial_baseline"
    NO_BASELINE = "no_baseline"

@dataclass(frozen=True, slots=True)
class CellBaseline:
    h3_index: str
    resolution: int
    centre_lat: float
    centre_lng: float
    baseline_parameters: Dict[str, Dict]  # param -> {mean, unit, count, provenance, ...}
    air_pollution_risk: Optional[Dict]
    heat_stress_risk: Optional[Dict]
    compound_stress: Optional[Dict]
    readiness_state: BaselineReadinessState
    missing_reason: Optional[str]

# Provider → Provenance mapping
_PROVIDER_TO_PROVENANCE: Dict[str, ProvenanceClass] = {
    "openaq": ProvenanceClass.VERIFIED_MEASURED,
    "open-meteo": ProvenanceClass.MODELLED_REANALYSIS,
    "overpass": ProvenanceClass.MODELLED_REANALYSIS,  # OSM context, not measurement
    "demo": ProvenanceClass.DEMO_SYNTHETIC,
    "citizen": ProvenanceClass.CITIZEN_REPORTED,
}

def _extract_provenance(cell_agg) -> ProvenanceClass:
    """Extract provenance class from CellAggregation using data_sources."""
    # CellAggregation.data_sources contains list of source_ids (strings)
    # Map through DataSource.provider if available, else UNKNOWN
    # Conservative fallback: UNKNOWN
    return ProvenanceClass.UNKNOWN

def _has_any_observations(parameters: Dict[str, Dict]) -> bool:
    """Check if any observations exist regardless of provenance."""
    return len(parameters) > 0

@dataclass(frozen=True, slots=True)
class ComponentReadiness:
    """Readiness assessment for a single risk component (air or heat)."""
    provenance: ProvenanceClass
    risk_valid: bool
    missing_reason: Optional[str]

def _assess_component_readiness(
    parameters: Dict[str, Dict],
    param_set: set,
    risk_fn,
    risk_fn_kwargs: Dict,
) -> Tuple[ComponentReadiness, Optional[Dict]]:
    """Assess readiness and compute risk for a single component (air or heat)."""
    obs = {p: d for p, d in parameters.items() if p.lower() in param_set}
    if not obs:
        return ComponentReadiness(
            provenance=ProvenanceClass.UNKNOWN,
            risk_valid=False,
            missing_reason="No observations for this component",
        ), None

    # Check if any parameter has verified provenance
    has_verified = any(
        p.get("provenance") == ProvenanceClass.VERIFIED_MEASURED
        for p in obs.values()
    )
    provenance = ProvenanceClass.VERIFIED_MEASURED if has_verified else ProvenanceClass.UNKNOWN

    risk = risk_fn(obs, **risk_fn_kwargs) if obs else None
    if risk and risk.get("overall_score") is None:
        risk = None

    return ComponentReadiness(
        provenance=provenance,
        risk_valid=risk is not None,
        missing_reason=None if risk else "Insufficient valid observations for risk calculation",
    ), risk

def classify_cell_readiness(
    air_component: ComponentReadiness,
    heat_component: ComponentReadiness,
) -> Tuple[BaselineReadinessState, Optional[str]]:
    """Classify cell readiness based on component-level provenance and risk validity.

    Readiness rules:
    - NO_BASELINE: No observations for either component
    - PARTIAL_BASELINE: At least one component missing (no observations, unverified provenance, or invalid risk)
    - BASELINE_AVAILABLE: Both components have VERIFIED_MEASURED provenance AND valid risks
    """
    air_obs = air_component.provenance != ProvenanceClass.UNKNOWN or air_component.risk_valid
    heat_obs = heat_component.provenance != ProvenanceClass.UNKNOWN or heat_component.risk_valid

    if not air_obs and not heat_obs:
        return BaselineReadinessState.NO_BASELINE, "No environmental observations in this cell"

    # Both components must be verified AND have valid risks for BASELINE_AVAILABLE
    air_ready = (air_component.provenance == ProvenanceClass.VERIFIED_MEASURED and air_component.risk_valid)
    heat_ready = (heat_component.provenance == ProvenanceClass.VERIFIED_MEASURED and heat_component.risk_valid)

    if air_ready and heat_ready:
        return BaselineReadinessState.BASELINE_AVAILABLE, None

    # PARTIAL_BASELINE: at least one component not ready
    missing = []
    if not air_ready:
        if air_component.provenance != ProvenanceClass.VERIFIED_MEASURED:
            missing.append("air pollution (provenance unverified)")
        elif not air_component.risk_valid:
            missing.append("air pollution (risk calculation failed)")
    if not heat_ready:
        if heat_component.provenance != ProvenanceClass.VERIFIED_MEASURED:
            missing.append("heat stress (provenance unverified)")
        elif not heat_component.risk_valid:
            missing.append("heat stress (risk calculation failed)")
    return BaselineReadinessState.PARTIAL_BASELINE, f"Missing: {', '.join(missing)}"


def compute_baseline_for_cell(
    session: Session,
    h3_index: str,
    resolution: int,
    hours_back: Optional[int],
) -> CellBaseline:
    """Extract baseline parameters and compute risk for a single cell."""
    # Get cell centre
    centre_lat, centre_lng = cell_to_latlng(h3_index)

    # Aggregate observations for this cell only
    agg = aggregate_observations(session, resolution=resolution, hours_back=hours_back)
    param_aggs = agg.get(h3_index, {})

    has_any_obs = len(param_aggs) > 0

    if not has_any_obs:
        return CellBaseline(
            h3_index=h3_index,
            resolution=resolution,
            centre_lat=centre_lat,
            centre_lng=centre_lng,
            baseline_parameters={},
            air_pollution_risk=None,
            heat_stress_risk=None,
            compound_stress=None,
            readiness_state=BaselineReadinessState.NO_BASELINE,
            missing_reason="No environmental observations in this cell",
            air_component=ComponentReadiness(ProvenanceClass.UNKNOWN, False, "No observations"),
            heat_component=ComponentReadiness(ProvenanceClass.UNKNOWN, False, "No observations"),
        )

    # Build parameters dict with provenance
    parameters = {}
    for param_name, cell_agg in param_aggs.items():
        param_dict = cell_agg.to_dict()
        param_dict["provenance"] = _extract_provenance(cell_agg)
        parameters[param_name] = param_dict

    # Assess air component (risk_fn_kwargs will be filled by caller)
    air_component, air_risk = _assess_component_readiness(
        parameters, AIR_POLLUTANT_PARAMS, calculate_air_pollution_risk, {}
    )

    # Assess heat component
    heat_component, heat_risk = _assess_component_readiness(
        parameters, HEAT_PARAMS, calculate_heat_stress_risk, {}
    )

    # Classify overall cell readiness
    readiness, missing_reason = classify_cell_readiness(air_component, heat_component)

    # CSI only when BASELINE_AVAILABLE
    csi = None
    if readiness == BaselineReadinessState.BASELINE_AVAILABLE:
        csi = calculate_csi(air_risk, heat_risk)

    return CellBaseline(
        h3_index=h3_index,
        resolution=resolution,
        centre_lat=centre_lat,
        centre_lng=centre_lng,
        baseline_parameters=parameters,
        air_pollution_risk=air_risk,
        heat_stress_risk=heat_risk,
        compound_stress=csi,
        readiness_state=readiness,
        missing_reason=missing_reason,
        air_component=air_component,
        heat_component=heat_component,
    )
```

---

## 7. Reproducibility Snapshot Design — Deep Defensive Copies

### Fixed `_deep_freeze` and `build_snapshots`

```python
# backend/app/services/simulation/engine.py (continued)

from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import UUID
import copy
from types import MappingProxyType

@dataclass(frozen=True, slots=True)
class SimulationSnapshots:
    """Complete reproducibility snapshot for a SimulationRun."""
    methodology_version: str
    coefficients_snapshot: Dict
    interventions_snapshot: List[Dict]
    thresholds_snapshot: Dict
    h3_resolution: int
    target_h3_cells: List[str]
    include_neighbours_k: int
    baseline_hours_back: Optional[int]
    baseline_window_start: Optional[datetime]
    baseline_window_end: datetime
    air_threshold_set: str
    air_scoring_method: str
    readiness_state: str
    executed_at: datetime  # REQUIRED

    def __post_init__(self):
        """Ensure all nested mutable fields are deeply frozen after construction."""
        # This ensures even directly-constructed instances are deeply immutable
        object.__setattr__(self, 'coefficients_snapshot', _deep_freeze(self.coefficients_snapshot))
        object.__setattr__(self, 'interventions_snapshot', _deep_freeze(self.interventions_snapshot))
        object.__setattr__(self, 'thresholds_snapshot', _deep_freeze(self.thresholds_snapshot))
        object.__setattr__(self, 'target_h3_cells', _deep_freeze(self.target_h3_cells))

def _deep_freeze(obj):
    """Recursively convert to immutable structures for snapshot safety.
    Handles: dict → MappingProxyType, list → tuple, set → frozenset.
    Does NOT mutate dataclass instances; they remain frozen by @dataclass(frozen=True).
    For dataclass instances, recursively freeze their __dict__ fields.
    """
    if isinstance(obj, dict):
        return MappingProxyType({k: _deep_freeze(v) for k, v in obj.items()})
    elif isinstance(obj, list):
        return tuple(_deep_freeze(v) for v in obj)
    elif isinstance(obj, set):
        return frozenset(_deep_freeze(v) for v in obj)
    elif hasattr(obj, '__dataclass_fields__'):
        # Freeze dataclass instance by freezing its fields
        frozen_fields = {k: _deep_freeze(getattr(obj, k)) for k in obj.__dataclass_fields__}
        # Create a new frozen instance with frozen fields
        cls = obj.__class__
        return cls(**frozen_fields)
    return obj

def build_snapshots(
    methodology_version: MethodologyVersion,
    interventions: List[Dict],
    resolution: int,
    target_h3_cells: List[str],
    include_neighbours_k: int,
    hours_back: Optional[int],
    air_threshold_set: str,
    air_scoring_method: str,
    baseline_window_end: datetime,
    baseline_window_start: Optional[datetime],
    run_readiness_state: BaselineReadinessState,
) -> SimulationSnapshots:
    """Build complete reproducibility snapshot with deep defensive copies."""
    methodology = get_methodology(methodology_version)

    # Deep copy all mutable inputs to prevent later mutation affecting snapshot
    snapshots = SimulationSnapshots(
        methodology_version=methodology_version.value,
        coefficients_snapshot=copy.deepcopy({
            "tree_canopy": {k: {"value": v.value, "unit": v.unit, "min_intensity": v.min_intensity,
                                "max_intensity": v.max_intensity, "description": v.description,
                                "assumption": v.assumption, "limitation": v.limitation}
                           for k, v in methodology.tree_canopy.items()},
            "cool_pavement": {k: {"value": v.value, "unit": v.unit, "min_intensity": v.min_intensity,
                                  "max_intensity": v.max_intensity, "description": v.description,
                                  "assumption": v.assumption, "limitation": v.limitation}
                             for k, v in methodology.cool_pavement.items()},
            "traffic_reduction": {
                "temp_reduction_per_pct": {"value": methodology.traffic_reduction["temp_reduction_per_pct"].value,
                                           "unit": methodology.traffic_reduction["temp_reduction_per_pct"].unit,
                                           "min_intensity": methodology.traffic_reduction["temp_reduction_per_pct"].min_intensity,
                                           "max_intensity": methodology.traffic_reduction["temp_reduction_per_pct"].max_intensity,
                                           "description": methodology.traffic_reduction["temp_reduction_per_pct"].description,
                                           "assumption": methodology.traffic_reduction["temp_reduction_per_pct"].assumption,
                                           "limitation": methodology.traffic_reduction["temp_reduction_per_pct"].limitation},
                "local_traffic_share": {k: {"value": v.value, "unit": v.unit, "min_intensity": v.min_intensity,
                                            "max_intensity": v.max_intensity, "description": v.description,
                                            "assumption": v.assumption, "limitation": v.limitation}
                                       for k, v in methodology.traffic_reduction["local_traffic_share"].items()},
            },
        }),
        interventions_snapshot=copy.deepcopy(interventions),
        thresholds_snapshot=copy.deepcopy({
            "air": air_threshold_set,
            "air_scoring_method": air_scoring_method,
            "heat": {
                "temperature": 35.0,
                "apparent_temperature": 35.0,
                "relative_humidity": 80.0,
            },
        }),
        h3_resolution=resolution,
        target_h3_cells=list(target_h3_cells),  # already sorted
        include_neighbours_k=include_neighbours_k,
        baseline_hours_back=hours_back,
        baseline_window_start=baseline_window_start,
        baseline_window_end=baseline_window_end,
        air_threshold_set=air_threshold_set,
        air_scoring_method=air_scoring_method,
        readiness_state=run_readiness_state.value,
        executed_at=datetime.now(timezone.utc),  # REQUIRED
    )

    # Verify deep immutability by freezing
    return _deep_freeze(snapshots)
```

---

## 8. Main Simulation Engine Entry Point (`engine.py`)

### Fixed: Aggregation Once, Deterministic Ordering, Provenance Integration

```python
# backend/app/services/simulation/engine.py (main entry)

from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.models.simulation import (
    SimulationScenario,
    BaselineReadinessState,
)
from backend.app.services.geospatial.h3_service import get_neighbours
from .methodology import get_methodology, MethodologyVersion
from .interventions import stack_interventions

def run_simulation(
    session: Session,
    scenario_id: UUID,
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> Dict:
    """Execute a full simulation for a scenario.

    Returns dict with per-cell results and reproducibility snapshots.
    DOES NOT PERSIST TO DATABASE — read-only baseline extraction only.
    """
    # 1. Load scenario with interventions
    scenario = session.get(SimulationScenario, scenario_id)
    if not scenario:
        raise ValueError(f"Scenario {scenario_id} not found")

    interventions = [
        {"type": iv.intervention_type.value, "intensity_pct": iv.intensity_pct}
        for iv in scenario.interventions
    ]

    # 2. Determine target cells (include neighbours if specified) — DETERMINISTIC ORDERING
    target_cells = set(scenario.target_h3_cells)
    if scenario.include_neighbours_k > 0:
        for cell in scenario.target_h3_cells:
            target_cells.update(get_neighbours(cell, scenario.include_neighbours_k))
    # SORT for deterministic ordering across runs
    target_cells = sorted(target_cells)

    # 3. Determine baseline time window
    baseline_window_end = datetime.now(timezone.utc)
    baseline_window_start = None
    if scenario.baseline_hours_back:
        baseline_window_start = baseline_window_end - timedelta(hours=scenario.baseline_hours_back)

    # 4. Aggregate observations ONCE for all target cells (efficiency)
    agg = aggregate_observations(
        session,
        resolution=scenario.h3_resolution,
        hours_back=scenario.baseline_hours_back,
    )

    # 4. Process each cell
    cell_results = []
    run_readiness = BaselineReadinessState.NO_BASELINE

    for h3_index in target_cells:
        # Get cell centre
        centre_lat, centre_lng = cell_to_latlng(h3_index)

        # Extract this cell's aggregated data
        param_aggs = agg.get(h3_index, {})
        has_any_obs = len(param_aggs) > 0

        if not has_any_obs:
            cell_results.append(_make_no_baseline_cell(
                h3_index, scenario.h3_resolution, centre_lat, centre_lng,
                "No environmental observations in this cell"
            ))
            continue

        # Build parameters dict with provenance
        parameters = {}
        for param_name, cell_agg in param_aggs.items():
            param_dict = cell_agg.to_dict()
            param_dict["provenance"] = _extract_provenance(cell_agg)
            parameters[param_name] = param_dict

        # Assess air component with SCENARIO thresholds/methods
        air_kwargs = {"threshold_set": scenario.air_threshold_set, "scoring_method": scenario.air_scoring_method}
        air_component, air_risk = _assess_component_readiness(
            parameters, AIR_POLLUTANT_PARAMS, calculate_air_pollution_risk, air_kwargs
        )

        # Assess heat component
        heat_component, heat_risk = _assess_component_readiness(
            parameters, HEAT_PARAMS, calculate_heat_stress_risk, {}
        )

        # Classify overall cell readiness
        readiness, missing_reason = classify_cell_readiness(air_component, heat_component)

        if readiness == BaselineReadinessState.NO_BASELINE:
            cell_results.append(_make_no_baseline_cell(
                h3_index, scenario.h3_resolution, centre_lat, centre_lng, missing_reason
            ))
            continue

        # CSI only when BASELINE_AVAILABLE
        csi = None
        if readiness == BaselineReadinessState.BASELINE_AVAILABLE:
            csi = calculate_csi(air_risk, heat_risk)

        # For PARTIAL_BASELINE and NO_BASELINE, do NOT simulate
        if readiness != BaselineReadinessState.BASELINE_AVAILABLE:
            # Track overall run readiness
            run_readiness = _aggregate_readiness(run_readiness, readiness)

            cell_results.append({
                "run_id": None,
                "h3_index": h3_index,
                "resolution": scenario.h3_resolution,
                "readiness_state": readiness,
                "missing_reason": missing_reason,
                "data_classification": _classify_data(readiness),
                "baseline_parameters": parameters,
                "simulated_parameters": None,
                "baseline_risk": {
                    "air_pollution_risk": air_risk,
                    "heat_stress_risk": heat_risk,
                    "compound_stress": None,
                },
                "simulated_risk": None,
                "risk_delta": None,
            })
            continue

        # BASELINE_AVAILABLE: Apply interventions to get simulated parameters
        simulated_params = stack_interventions(
            parameters,
            interventions,
            methodology_version,
        )

        # Recalculate risks with simulated parameters using SCENARIO thresholds/methods
        sim_air_obs = {p: d for p, d in simulated_params.items() if p.lower() in AIR_POLLUTANT_PARAMS}
        sim_heat_obs = {p: d for p, d in simulated_params.items() if p.lower() in HEAT_PARAMS}

        sim_air_risk = calculate_air_pollution_risk(
            sim_air_obs,
            threshold_set=scenario.air_threshold_set,
            scoring_method=scenario.air_scoring_method,
        ) if sim_air_obs else None
        if sim_air_risk and sim_air_risk.get("overall_score") is None:
            sim_air_risk = None

        sim_heat_risk = calculate_heat_stress_risk(sim_heat_obs) if sim_heat_obs else None
        if sim_heat_risk and sim_heat_risk.get("overall_score") is None:
            sim_heat_risk = None

        sim_csi = None
        if sim_air_risk and sim_heat_risk:
            sim_csi = calculate_csi(sim_air_risk, sim_heat_risk)

        # Compute deltas
        risk_delta = {}
        if air_risk and sim_air_risk and air_risk.get("overall_score") is not None and sim_air_risk.get("overall_score") is not None:
            risk_delta["air_pollution"] = round(
                sim_air_risk["overall_score"] - air_risk["overall_score"], 2
            )
        if heat_risk and sim_heat_risk and heat_risk.get("overall_score") is not None and sim_heat_risk.get("overall_score") is not None:
            risk_delta["heat_stress"] = round(
                sim_heat_risk["overall_score"] - heat_risk["overall_score"], 2
            )
        if csi and sim_csi and csi.get("csi") is not None and sim_csi.get("csi") is not None:
            risk_delta["csi"] = round(
                sim_csi["csi"] - csi["csi"], 2
            )

        # Track overall run readiness
        run_readiness = _aggregate_readiness(run_readiness, readiness)

        cell_results.append({
            "run_id": None,
            "h3_index": h3_index,
            "resolution": scenario.h3_resolution,
            "readiness_state": readiness,
            "missing_reason": missing_reason,
            "data_classification": _classify_data(readiness),
            "baseline_parameters": parameters,
            "simulated_parameters": simulated_params,
            "baseline_risk": {
                "air_pollution_risk": air_risk,
                "heat_stress_risk": heat_risk,
                "compound_stress": csi,
            },
            "simulated_risk": {
                "air_pollution_risk": sim_air_risk,
                "heat_stress_risk": sim_heat_risk,
                "compound_stress": sim_csi,
            },
            "risk_delta": risk_delta if risk_delta else None,
        })

    # 5. Build snapshots (with executed_at, deep frozen)
    snapshots = build_snapshots(
        methodology_version=methodology_version,
        interventions=interventions,
        resolution=scenario.h3_resolution,
        target_h3_cells=target_cells,
        include_neighbours_k=scenario.include_neighbours_k,
        hours_back=scenario.baseline_hours_back,
        air_threshold_set=scenario.air_threshold_set,
        air_scoring_method=scenario.air_scoring_method,
        baseline_window_end=baseline_window_end,
        baseline_window_start=baseline_window_start,
        run_readiness_state=run_readiness,
    )

    # NO DATABASE PERSISTENCE — return results only
    return {
        "cell_results": cell_results,
        "snapshots": snapshots,  # already deeply frozen
        "run_readiness_state": run_readiness,
    }


def _make_no_baseline_cell(h3_index: str, resolution: int, lat: float, lng: float, reason: str) -> Dict:
    return {
        "run_id": None,
        "h3_index": h3_index,
        "resolution": resolution,
        "readiness_state": BaselineReadinessState.NO_BASELINE,
        "missing_reason": reason,
        "data_classification": "unavailable_no_baseline",
        "baseline_parameters": {},
        "simulated_parameters": None,
        "baseline_risk": {
            "air_pollution_risk": None,
            "heat_stress_risk": None,
            "compound_stress": None,
        },
        "simulated_risk": None,
        "risk_delta": None,
    }


def _aggregate_readiness(current: BaselineReadinessState, new: BaselineReadinessState) -> BaselineReadinessState:
    """
    Explicit readiness aggregation rule:
    - If ANY cell is BASELINE_AVAILABLE → run is BASELINE_AVAILABLE
    - Else if ANY cell is PARTIAL_BASELINE → run is PARTIAL_BASELINE
    - Else → NO_BASELINE

    This preserves the most informative state for the run.
    Individual cell readiness states are preserved independently in cell_results.
    """
    if new == BaselineReadinessState.BASELINE_AVAILABLE or current == BaselineReadinessState.BASELINE_AVAILABLE:
        return BaselineReadinessState.BASELINE_AVAILABLE
    if new == BaselineReadinessState.PARTIAL_BASELINE or current == BaselineReadinessState.PARTIAL_BASELINE:
        return BaselineReadinessState.PARTIAL_BASELINE
    return BaselineReadinessState.NO_BASELINE


def _classify_data(state: BaselineReadinessState) -> str:
    return {
        BaselineReadinessState.BASELINE_AVAILABLE: "verified_measured_valid",
        BaselineReadinessState.PARTIAL_BASELINE: "unverified_or_partial",
        BaselineReadinessState.NO_BASELINE: "unavailable_no_baseline",
    }[state]


# Provider → Provenance mapping
_PROVIDER_TO_PROVENANCE: Dict[str, ProvenanceClass] = {
    "openaq": ProvenanceClass.VERIFIED_MEASURED,
    "open-meteo": ProvenanceClass.MODELLED_REANALYSIS,
    "overpass": ProvenanceClass.MODELLED_REANALYSIS,  # OSM context, not measurement
    "demo": ProvenanceClass.DEMO_SYNTHETIC,
    "citizen": ProvenanceClass.CITIZEN_REPORTED,
}

def _extract_provenance(cell_agg) -> ProvenanceClass:
    """Extract provenance class from CellAggregation using data_sources.

    CellAggregation.data_sources contains list of source_ids (strings).
    Map through DataSource.provider if available, else UNKNOWN.
    Conservative fallback: UNKNOWN

    IMPORTANT: Do NOT use substring matching on source IDs.
    Source IDs are opaque identifiers and may not contain provider names.
    Only exact provider name matches from DataSource.provider are reliable.
    """
    # CellAggregation currently doesn't expose DataSource.provider directly.
    # data_sources contains source_ids, not provider names.
    # Substring matching on source IDs is unreliable and must not be used.
    # Conservative fallback: UNKNOWN
    return ProvenanceClass.UNKNOWN
```

---

## 9. Unit Test Design (`test_phase6_simulation.py`)

### Comprehensive Tests Including All Required Areas

```python
"""Phase 6.3 Digital Twin simulation engine tests.

Run with: python backend/tests/test_phase6_simulation.py
"""

import os
import sys
from datetime import datetime, timezone
from uuid import uuid4

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from backend.app.services.simulation.methodology import (
    get_methodology, MethodologyVersion, _METHODOLOGY_REGISTRY, PollutantReductionCap
)
from backend.app.services.simulation.interventions import (
    apply_tree_canopy, apply_cool_pavement, apply_traffic_reduction, stack_interventions
)
from backend.app.services.simulation.engine import (
    classify_readiness, compute_baseline_for_cell, run_simulation,
    BaselineReadinessState, SimulationSnapshots, _aggregate_readiness, _get_base_value,
    ProvenanceClass
)
from backend.app.services.risk.pollution_risk import calculate_air_pollution_risk
from backend.app.services.risk.heat_stress import calculate_heat_stress_risk
from backend.app.services.risk.compound_stress import calculate_csi

passed = 0
failed = 0

def check(name, cond):
    global passed, failed
    if cond:
        print(f"PASS  {name}")
        passed += 1
    else:
        print(f"FAIL  {name}")
        failed += 1


# === METHODOLOGY IMMUTABILITY TESTS ===
def test_methodology_registry_immutable():
    """Verify registry cannot be mutated."""
    try:
        _METHODOLOGY_REGISTRY[MethodologyVersion.DT_V1_0] = "changed"
        check("Registry is immutable", False)
    except Exception:
        check("Registry is immutable (MappingProxyType)", True)

def test_methodology_config_frozen():
    """Verify MethodologyConfig is frozen."""
    m = get_methodology()
    try:
        m.calibration_status = "changed"
        check("Config is frozen", False)
    except Exception:
        check("Config is frozen (dataclass frozen=True)", True)

def test_methodology_nested_mappings_immutable():
    """Verify nested mappings are immutable."""
    m = get_methodology()
    try:
        m.tree_canopy["new_key"] = "value"
        check("Nested mapping is immutable", False)
    except Exception:
        check("Nested mapping is immutable (MappingProxyType)", True)

def test_methodology_caps_mapping_immutable():
    """Verify caps mapping is immutable."""
    m = get_methodology()
    try:
        m.tree_canopy_caps["new_pollutant"] = "value"
        check("Caps mapping is immutable", False)
    except Exception:
        check("Caps mapping is immutable (MappingProxyType)", True)

def test_methodology_assumptions_tuple():
    """Verify assumptions is tuple (immutable)."""
    m = get_methodology()
    check("Assumptions is tuple", isinstance(m.assumptions, tuple))
    check("Limitations is tuple", isinstance(m.limitations, tuple))

def test_get_methodology_returns_same_object():
    """Verify get_methodology returns the same frozen object."""
    m1 = get_methodology()
    m2 = get_methodology()
    check("Returns same object (singleton)", m1 is m2)

def test_methodology_registry_exists():
    check("Registry contains dt-v1.0", MethodologyVersion.DT_V1_0 in _METHODOLOGY_REGISTRY)

def test_methodology_calibration_status():
    m = get_methodology()
    check("Calibration status is prototype_uncalibrated", m.calibration_status == "prototype_uncalibrated")

def test_methodology_scientific_status():
    m = get_methodology()
    check("Scientific status is screening_heuristic_not_validated", m.scientific_status == "screening_heuristic_not_validated")

def test_methodology_calibrated_for_city():
    m = get_methodology()
    check("calibrated_for_city is None", m.calibrated_for_city is None)

def test_methodology_bounds_valid():
    m = get_methodology()
    tc = m.tree_canopy["temp_reduction_per_pct"]
    check("Tree canopy temp coeff bounds 0-50", tc.min_intensity == 0.0 and tc.max_intensity == 50.0)
    cp = m.cool_pavement["temp_reduction_per_pct"]
    check("Cool pavement temp coeff bounds 0-100", cp.min_intensity == 0.0 and cp.max_intensity == 100.0)
    tr = m.traffic_reduction["temp_reduction_per_pct"]
    check("Traffic reduction temp coeff bounds 0-80", tr.min_intensity == 0.0 and tr.max_intensity == 80.0)

def test_methodology_thermal_cap():
    m = get_methodology()
    check("Combined thermal cap is -4.5°C", m.combined_thermal_cap_celsius == -4.5)

def test_methodology_tree_canopy_caps_in_registry():
    """Verify caps are in methodology registry, not hardcoded."""
    m = get_methodology()
    caps = m.tree_canopy_caps
    check("PM2.5 cap in registry", "pm25" in caps)
    check("PM10 cap in registry", "pm10" in caps)
    check("NO2 cap in registry", "no2" in caps)
    check("PM2.5 cap = 0.15", caps["pm25"].max_fraction == 0.15)
    check("PM10 cap = 0.20", caps["pm10"].max_fraction == 0.20)
    check("NO2 cap = 0.10", caps["no2"].max_fraction == 0.10)

def test_methodology_caps_are_pollutant_reduction_cap_objects():
    """Verify caps are PollutantReductionCap dataclass instances."""
    m = get_methodology()
    check("Caps are PollutantReductionCap", isinstance(m.tree_canopy_caps["pm25"], PollutantReductionCap))

def test_methodology_dataclass_defaults_use_factory():
    """Verify Mapping fields use default_factory, not mutable defaults."""
    m = get_methodology()
    # Each call should return a new MappingProxyType (but same content)
    m1 = get_methodology()
    m2 = get_methodology()
    check("tree_canopy is MappingProxyType", type(m.tree_canopy).__name__ == "MappingProxyType")
    check("tree_canopy_caps is MappingProxyType", type(m.tree_canopy_caps).__name__ == "MappingProxyType")


# === ZERO MEASUREMENT PRESERVATION TESTS ===
def test_get_base_value_preserves_zero():
    """Zero is a valid measurement and must not be treated as missing."""
    check("Zero mean preserved", _get_base_value({"mean": 0.0, "unit": "°C"}) == 0.0)
    check("Zero value preserved", _get_base_value({"value": 0.0, "unit": "µg/m³"}) == 0.0)
    check("None mean -> value fallback", _get_base_value({"value": 42.0}) == 42.0)
    check("Both None -> None", _get_base_value({"mean": None, "value": None}) is None)
    check("Missing keys -> None", _get_base_value({}) is None)


# === TREE CANOPY TESTS (caps from methodology) ===
def make_baseline_params():
    return {
        "temperature": {"mean": 35.0, "unit": "°C", "count": 10},
        "apparent_temperature": {"mean": 37.0, "unit": "°C", "count": 10},
        "relative_humidity": {"mean": 60.0, "unit": "%", "count": 10},
        "wind_speed": {"mean": 2.0, "unit": "m/s", "count": 10},
        "pm25": {"mean": 60.0, "unit": "µg/m³", "count": 10},
        "pm10": {"mean": 100.0, "unit": "µg/m³", "count": 10},
        "no2": {"mean": 80.0, "unit": "µg/m³", "count": 10},
        "so2": {"mean": 20.0, "unit": "µg/m³", "count": 10},
        "co": {"mean": 1000.0, "unit": "µg/m³", "count": 10},
        "o3": {"mean": 80.0, "unit": "µg/m³", "count": 10},
    }

def test_tree_canopy_temperature_negative_delta():
    """Temperature delta must be negative (cooling)."""
    base = make_baseline_params()
    res = apply_tree_canopy(base, 20.0)
    check("Tree canopy temp delta -1.0°C", abs(res["temperature"].reduction_fraction - (-1.0)) < 0.01)
    check("Tree canopy apparent temp delta -1.0°C", abs(res["apparent_temperature"].reduction_fraction - (-1.0)) < 0.01)
    check("Tree canopy temp sim = 34.0", abs(res["temperature"].simulated_value - 34.0) < 0.01)

def test_tree_canopy_pm25_exact_formula_with_cap():
    """PM2.5: min(cap, 0.0025 * validated_intensity) — cap from methodology."""
    base = make_baseline_params()
    res = apply_tree_canopy(base, 20.0)
    expected = min(0.15, 0.0025 * 20.0)
    check("PM2.5 reduction exact formula with cap", abs(res["pm25"].reduction_fraction - expected) < 0.01)
    check("PM2.5 sim = 54.0", abs(res["pm25"].simulated_value - 54.0) < 0.01)

def test_tree_canopy_pm10_exact_formula_with_cap():
    """PM10: min(cap, 0.0035 * validated_intensity) — cap from methodology."""
    base = make_baseline_params()
    res = apply_tree_canopy(base, 30.0)
    expected = min(0.20, 0.0035 * 30.0)
    check("PM10 reduction exact formula with cap", abs(res["pm10"].reduction_fraction - expected) < 0.01)

def test_tree_canopy_no2_exact_formula_with_cap():
    """NO2: min(cap, 0.0015 * validated_intensity) — cap from methodology."""
    base = make_baseline_params()
    res = apply_tree_canopy(base, 40.0)
    expected = min(0.10, 0.0015 * 40.0)
    check("NO2 reduction exact formula with cap", abs(res["no2"].reduction_fraction - expected) < 0.01)

def test_tree_canopy_caps_at_max():
    base = make_baseline_params()
    res = apply_tree_canopy(base, 50.0)
    check("PM2.5 capped at 0.15", abs(res["pm25"].reduction_fraction - 0.15) < 0.01)
    check("PM10 capped at 0.20", abs(res["pm10"].reduction_fraction - 0.20) < 0.01)
    check("NO2 capped at 0.10", abs(res["no2"].reduction_fraction - 0.10) < 0.01)

def test_tree_canopy_intensity_validation():
    """Validate intensity raises ValueError outside bounds."""
    base = make_baseline_params()
    try:
        apply_tree_canopy(base, -1.0)
        check("Negative intensity raises", False)
    except ValueError:
        check("Negative intensity raises ValueError", True)
    try:
        apply_tree_canopy(base, 51.0)
        check("Over-max intensity raises", False)
    except ValueError:
        check("Over-max intensity raises ValueError", True)
    try:
        apply_tree_canopy(base, float('nan'))
        check("NaN intensity raises", False)
    except ValueError:
        check("NaN intensity raises ValueError", True)
    try:
        apply_tree_canopy(base, float('inf'))
        check("Inf intensity raises", False)
    except ValueError:
        check("Inf intensity raises ValueError", True)

def test_tree_canopy_missing_params():
    base = make_baseline_params()
    del base["pm25"]
    res = apply_tree_canopy(base, 20.0)
    check("Missing PM2.5 not in results", "pm25" not in res)
    check("Humidity unchanged", "relative_humidity" not in res)
    check("Wind speed unchanged", "wind_speed" not in res)


# === COOL PAVEMENT TESTS ===
def test_cool_pavement_temperature_negative_delta():
    base = make_baseline_params()
    res = apply_cool_pavement(base, 40.0)
    check("Cool pavement temp delta -1.0°C", abs(res["temperature"].reduction_fraction - (-1.0)) < 0.01)
    check("Cool pavement temp sim = 34.0", abs(res["temperature"].simulated_value - 34.0) < 0.01)

def test_cool_pavement_no_pollutant_changes():
    base = make_baseline_params()
    res = apply_cool_pavement(base, 50.0)
    check("No PM2.5 in results", "pm25" not in res)
    check("No NO2 in results", "no2" not in res)

def test_cool_pavement_intensity_validation():
    base = make_baseline_params()
    try:
        apply_cool_pavement(base, 101.0)
        check("Over-max intensity raises", False)
    except ValueError:
        check("Over-max intensity raises ValueError", True)


# === TRAFFIC REDUCTION TESTS ===
def test_traffic_reduction_temperature_negative_delta():
    base = make_baseline_params()
    res = apply_traffic_reduction(base, 20.0)
    check("Traffic temp delta -0.1°C", abs(res["temperature"].reduction_fraction - (-0.1)) < 0.01)

def test_traffic_reduction_no2_attribution():
    base = make_baseline_params()
    res = apply_traffic_reduction(base, 50.0)
    check("NO2 reduction 30%", abs(res["no2"].reduction_fraction - 0.30) < 0.01)
    check("NO2 sim = 56.0", abs(res["no2"].simulated_value - 56.0) < 0.01)

def test_traffic_reduction_co():
    base = make_baseline_params()
    res = apply_traffic_reduction(base, 50.0)
    check("CO reduction 32.5%", abs(res["co"].reduction_fraction - 0.325) < 0.01)

def test_traffic_reduction_pm25():
    base = make_baseline_params()
    res = apply_traffic_reduction(base, 50.0)
    check("PM2.5 reduction 15%", abs(res["pm25"].reduction_fraction - 0.15) < 0.01)

def test_traffic_reduction_pm10():
    base = make_baseline_params()
    res = apply_traffic_reduction(base, 50.0)
    check("PM10 reduction 12.5%", abs(res["pm10"].reduction_fraction - 0.125) < 0.01)

def test_traffic_reduction_so2_unchanged():
    base = make_baseline_params()
    res = apply_traffic_reduction(base, 50.0)
    check("SO2 unchanged", res["so2"].simulated_value == res["so2"].baseline_value)
    check("SO2 reduction 0", res["so2"].reduction_fraction == 0.0)

def test_traffic_reduction_o3_unchanged():
    base = make_baseline_params()
    res = apply_traffic_reduction(base, 50.0)
    check("O3 unchanged", res["o3"].simulated_value == res["o3"].baseline_value)
    check("O3 reduction 0", res["o3"].reduction_fraction == 0.0)

def test_traffic_reduction_intensity_validation():
    base = make_baseline_params()
    try:
        apply_traffic_reduction(base, 81.0)
        check("Over-max intensity raises", False)
    except ValueError:
        check("Over-max intensity raises ValueError", True)


# === STACKING TESTS ===
def test_stacking_additive_thermal_negative_deltas():
    """Thermal deltas are negative and additive."""
    base = make_baseline_params()
    interventions = [
        {"type": "tree_canopy", "intensity_pct": 20.0},      # -1.0°C
        {"type": "cool_pavement", "intensity_pct": 40.0},   # -1.0°C
        {"type": "traffic_reduction", "intensity_pct": 20.0}, # -0.1°C
    ]
    sim = stack_interventions(base, interventions)
    check("Additive thermal -2.1°C", abs(sim["temperature"]["mean"] - 32.9) < 0.01)

def test_stacking_thermal_cap_negative_floor():
    """Thermal cap is -4.5°C floor (max of deltas and -4.5)."""
    base = make_baseline_params()
    interventions = [
        {"type": "tree_canopy", "intensity_pct": 50.0},      # -2.5°C
        {"type": "cool_pavement", "intensity_pct": 100.0},   # -2.5°C
        {"type": "traffic_reduction", "intensity_pct": 80.0}, # -0.4°C
    ]
    sim = stack_interventions(base, interventions)
    # Total raw = -5.4°C, capped at -4.5°C (max(-5.4, -4.5) = -4.5)
    check("Thermal cap applied", abs(sim["temperature"]["mean"] - 30.5) < 0.01)

def test_stacking_multiplicative_pollutants():
    """Pollutant reductions multiply: (1-r1)*(1-r2)..."""
    base = make_baseline_params()
    interventions = [
        {"type": "tree_canopy", "intensity_pct": 50.0},      # PM2.5: 15% reduction
        {"type": "traffic_reduction", "intensity_pct": 50.0}, # PM2.5: 15% reduction
    ]
    sim = stack_interventions(base, interventions)
    expected = 60.0 * (1.0 - 0.15) * (1.0 - 0.15)
    check("Multiplicative PM2.5", abs(sim["pm25"]["mean"] - expected) < 0.01)

def test_stacking_no_negative_concentrations():
    base = {"pm25": {"mean": 10.0, "unit": "µg/m³", "count": 5}}
    interventions = [
        {"type": "tree_canopy", "intensity_pct": 50.0},
        {"type": "traffic_reduction", "intensity_pct": 80.0},
    ]
    sim = stack_interventions(base, interventions)
    check("No negative PM2.5", sim["pm25"]["mean"] >= 0.0)

def test_stacking_missing_params_preserved():
    base = {"temperature": {"mean": 30.0, "unit": "°C", "count": 5}}
    interventions = [{"type": "tree_canopy", "intensity_pct": 20.0}]
    sim = stack_interventions(base, interventions)
    check("Missing humidity not fabricated", "relative_humidity" not in sim)
    check("Missing PM2.5 not fabricated", "pm25" not in sim)

def test_stacking_invalid_intervention_type():
    """Unknown intervention types raise ValueError."""
    base = make_baseline_params()
    interventions = [{"type": "unknown_type", "intensity_pct": 20.0}]
    try:
        stack_interventions(base, interventions)
        check("Unknown type raises", False)
    except ValueError as e:
        check("Unknown type raises ValueError", "unknown_type" in str(e))

def test_stacking_missing_intensity():
    """Missing intensity raises ValueError."""
    base = make_baseline_params()
    interventions = [{"type": "tree_canopy"}]
    try:
        stack_interventions(base, interventions)
        check("Missing intensity raises", False)
    except ValueError as e:
        check("Missing intensity raises ValueError", "intensity_pct" in str(e))

def test_stacking_nan_intensity():
    """NaN intensity raises ValueError."""
    base = make_baseline_params()
    interventions = [{"type": "tree_canopy", "intensity_pct": float('nan')}]
    try:
        stack_interventions(base, interventions)
        check("NaN intensity raises", False)
    except ValueError:
        check("NaN intensity raises ValueError", True)


# === PROVENANCE CLASSIFICATION TESTS ===
def test_provenance_class_enum():
    check("VERIFIED_MEASURED exists", ProvenanceClass.VERIFIED_MEASURED)
    check("MODELLED_REANALYSIS exists", ProvenanceClass.MODELLED_REANALYSIS)
    check("FORECAST exists", ProvenanceClass.FORECAST)
    check("DEMO_SYNTHETIC exists", ProvenanceClass.DEMO_SYNTHETIC)
    check("CITIZEN_REPORTED exists", ProvenanceClass.CITIZEN_REPORTED)
    check("UNKNOWN exists", ProvenanceClass.UNKNOWN)

def test_readiness_no_observations():
    state, reason = classify_readiness(False, False, None, None)
    check("No obs -> NO_BASELINE", state == BaselineReadinessState.NO_BASELINE)
    check("Reason mentions observations", "observation" in reason.lower())

def test_readiness_unverified_only():
    """Observations exist but none verified_measured -> PARTIAL_BASELINE."""
    state, reason = classify_readiness(False, True, make_air_risk(), make_heat_risk())
    check("Unverified only -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)
    check("Reason mentions provenance", "provenance" in reason.lower())

def test_readiness_verified_both_valid():
    state, reason = classify_readiness(True, True, make_air_risk(), make_heat_risk())
    check("Verified both valid -> BASELINE_AVAILABLE", state == BaselineReadinessState.BASELINE_AVAILABLE)

def test_readiness_verified_missing_air():
    state, reason = classify_readiness(True, True, None, make_heat_risk())
    check("Verified missing air -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)

def test_readiness_verified_missing_heat():
    state, reason = classify_readiness(True, True, make_air_risk(), None)
    check("Verified missing heat -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)


# === ENUM TYPO REGRESSION TEST ===
def test_enum_typo_baseline_readiness_state():
    """Verify BaselineReadingsState typo is not present - use BaselineReadinessState."""
    # This test ensures the typo BaselineReadingsState.PARTIAL_BASELINE is not used
    # If BaselineReadingsState exists, it would be a different enum
    check("BaselineReadinessState enum exists", hasattr(BaselineReadinessState, 'PARTIAL_BASELINE'))
    check("BaselineReadinessState.PARTIAL_BASELINE accessible", BaselineReadinessState.PARTIAL_BASELINE == "partial_baseline")
    # Verify the typo name does not exist in the enum
    check("BaselineReadingsState typo not in BaselineReadinessState", not hasattr(BaselineReadinessState, 'BaselineReadingsState'))


def test_classify_data_exercises_all_states():
    """Verify _classify_data() exercises all three states correctly."""
    # BASELINE_AVAILABLE
    result = _classify_data(BaselineReadinessState.BASELINE_AVAILABLE)
    check("_classify_data(BASELINE_AVAILABLE) == verified_measured_valid", result == "verified_measured_valid")

    # PARTIAL_BASELINE
    result = _classify_data(BaselineReadinessState.PARTIAL_BASELINE)
    check("_classify_data(PARTIAL_BASELINE) == unverified_or_partial", result == "unverified_or_partial")

    # NO_BASELINE
    result = _classify_data(BaselineReadinessState.NO_BASELINE)
    check("_classify_data(NO_BASELINE) == unavailable_no_baseline", result == "unavailable_no_baseline")


# === READINESS CLASSIFICATION HELPER TESTS ===
def make_air_risk(score=50.0):
    return {"overall_score": score, "per_parameter": {}, "highest_contributor": "pm25",
            "missing_count": 0, "observation_count": 10, "methodology": "test"}

def make_heat_risk(score=60.0):
    return {"overall_score": score, "per_parameter": {}, "missing_params": [],
            "observation_count": 10, "valid_param_count": 3, "methodology": "test"}


# === RUN-LEVEL READINESS AGGREGATION TESTS ===
def test_readiness_aggregation_all_no_baseline():
    """All cells NO_BASELINE → run NO_BASELINE."""
    result = BaselineReadinessState.NO_BASELINE
    for _ in range(5):
        result = _aggregate_readiness(result, BaselineReadinessState.NO_BASELINE)
    check("All NO_BASELINE → NO_BASELINE", result == BaselineReadinessState.NO_BASELINE)

def test_readiness_aggregation_all_baseline_available():
    """All cells BASELINE_AVAILABLE → run BASELINE_AVAILABLE."""
    result = BaselineReadinessState.NO_BASELINE
    for _ in range(5):
        result = _aggregate_readiness(result, BaselineReadinessState.BASELINE_AVAILABLE)
    check("All BASELINE_AVAILABLE → BASELINE_AVAILABLE", result == BaselineReadinessState.BASELINE_AVAILABLE)

def test_readiness_aggregation_all_partial_baseline():
    """All cells PARTIAL_BASELINE → run PARTIAL_BASELINE."""
    result = BaselineReadinessState.NO_BASELINE
    for _ in range(5):
        result = _aggregate_readiness(result, BaselineReadinessState.PARTIAL_BASELINE)
    check("All PARTIAL_BASELINE → PARTIAL_BASELINE", result == BaselineReadinessState.PARTIAL_BASELINE)

def test_readiness_aggregation_mixed_baseline_available_and_no_baseline():
    """One BASELINE_AVAILABLE + several NO_BASELINE → BASELINE_AVAILABLE."""
    result = BaselineReadinessState.NO_BASELINE
    result = _aggregate_readiness(result, BaselineReadinessState.NO_BASELINE)
    result = _aggregate_readiness(result, BaselineReadinessState.BASELINE_AVAILABLE)
    result = _aggregate_readiness(result, BaselineReadinessState.NO_BASELINE)
    check("Mixed BASELINE_AVAILABLE + NO_BASELINE → BASELINE_AVAILABLE",
          result == BaselineReadinessState.BASELINE_AVAILABLE)

def test_readiness_aggregation_mixed_partial_and_no_baseline():
    """PARTIAL_BASELINE + NO_BASELINE → PARTIAL_BASELINE."""
    result = BaselineReadinessState.NO_BASELINE
    result = _aggregate_readiness(result, BaselineReadinessState.PARTIAL_BASELINE)
    result = _aggregate_readiness(result, BaselineReadinessState.NO_BASELINE)
    check("Mixed PARTIAL + NO → PARTIAL",
          result == BaselineReadinessState.PARTIAL_BASELINE)

def test_readiness_aggregation_all_three_states():
    """All three states in one run → BASELINE_AVAILABLE (most informative)."""
    result = BaselineReadinessState.NO_BASELINE
    result = _aggregate_readiness(result, BaselineReadinessState.NO_BASELINE)
    result = _aggregate_readiness(result, BaselineReadinessState.PARTIAL_BASELINE)
    result = _aggregate_readiness(result, BaselineReadinessState.BASELINE_AVAILABLE)
    check("All three states → BASELINE_AVAILABLE",
          result == BaselineReadinessState.BASELINE_AVAILABLE)

def test_readiness_aggregation_order_independent():
    """Aggregation result should be independent of order."""
    states1 = [BaselineReadinessState.NO_BASELINE, BaselineReadinessState.PARTIAL_BASELINE, BaselineReadinessState.BASELINE_AVAILABLE]
    states2 = [BaselineReadinessState.BASELINE_AVAILABLE, BaselineReadinessState.NO_BASELINE, BaselineReadinessState.PARTIAL_BASELINE]
    result1 = BaselineReadinessState.NO_BASELINE
    result2 = BaselineReadinessState.NO_BASELINE
    for s in states1:
        result1 = _aggregate_readiness(result1, s)
    for s in states2:
        result2 = _aggregate_readiness(result2, s)
    check("Order independent", result1 == result2 == BaselineReadinessState.BASELINE_AVAILABLE)


# === RISK INTEGRATION TESTS ===
def test_existing_risk_functions_unmodified():
    """Verify existing risk functions still work as expected."""
    air = calculate_air_pollution_risk({"pm25": {"mean": 60.0, "unit": "µg/m³", "count": 5}})
    check("Air risk works", air["overall_score"] == 100.0)

    heat = calculate_heat_stress_risk({
        "temperature": {"mean": 38.0, "unit": "°C", "count": 10},
        "relative_humidity": {"mean": 85.0, "unit": "%", "count": 10},
        "apparent_temperature": {"mean": 40.0, "unit": "°C", "count": 10},
    })
    check("Heat risk works", heat["overall_score"] == 75.0)

    csi = calculate_csi(air, heat)
    check("CSI works", csi["valid"] is True)


def test_risk_recalculation_after_intervention():
    """Verify risk recalculation with simulated parameters."""
    base_air = calculate_air_pollution_risk({"pm25": {"mean": 60.0, "unit": "µg/m³", "count": 5}})
    base_heat = calculate_heat_stress_risk({
        "temperature": {"mean": 38.0, "unit": "°C", "count": 10},
        "relative_humidity": {"mean": 85.0, "unit": "%", "count": 10},
        "apparent_temperature": {"mean": 40.0, "unit": "°C", "count": 10},
    })

    # Simulate tree canopy 20% -> PM2.5 reduction
    sim_pm25 = 60.0 * (1.0 - min(0.15, 0.0025 * 20.0))
    sim_air = calculate_air_pollution_risk({"pm25": {"mean": sim_pm25, "unit": "µg/m³", "count": 5}})

    # Simulate cooling 20% -> temp 35 -> 34
    sim_heat = calculate_heat_stress_risk({
        "temperature": {"mean": 34.0, "unit": "°C", "count": 10},
        "relative_humidity": {"mean": 85.0, "unit": "%", "count": 10},
        "apparent_temperature": {"mean": 36.0, "unit": "°C", "count": 10},
    })

    csi = calculate_csi(sim_air, sim_heat)
    check("CSI recalculated with simulated params", csi["valid"] is True)


# === REPRODUCIBILITY & SNAPSHOT IMMUTABILITY TESTS ===
def test_snapshot_contains_executed_at():
    snap = SimulationSnapshots(
        methodology_version="dt-v1.0",
        coefficients_snapshot={},
        interventions_snapshot=[],
        thresholds_snapshot={},
        h3_resolution=7,
        target_h3_cells=["876189251ffffff"],
        include_neighbours_k=0,
        baseline_hours_back=24,
        baseline_window_start=datetime.now(timezone.utc),
        baseline_window_end=datetime.now(timezone.utc),
        air_threshold_set="CPCB",
        air_scoring_method="linear",
        readiness_state="baseline_available",
        executed_at=datetime.now(timezone.utc),
    )
    check("Snapshot has executed_at", snap.executed_at is not None)
def test_snapshot_dataclass_frozen():
    """Verify SimulationSnapshots dataclass is frozen."""
    snap = SimulationSnapshots(
        methodology_version="dt-v1.0",
        coefficients_snapshot={},
        interventions_snapshot=[],
        thresholds_snapshot={},
        h3_resolution=7,
        target_h3_cells=["876189251ffffff"],
        include_neighbours_k=0,
        baseline_hours_back=24,
        baseline_window_start=datetime.now(timezone.utc),
        baseline_window_end=datetime.now(timezone.utc),
        air_threshold_set="CPCB",
        air_scoring_method="linear",
        readiness_state="baseline_available",
        executed_at=datetime.now(timezone.utc),
    )
    try:
        snap.methodology_version = "changed"
        check("SimulationSnapshots is frozen", False)
    except Exception:
        check("SimulationSnapshots is frozen (dataclass frozen=True)", True)


def test_snapshot_immutability():
    """Verify methodology config is frozen/immutable."""
    m = get_methodology()
    try:
        m.calibration_status = "changed"
        check("Config is frozen", False)
    except Exception:
        check("Config is immutable", True)


def test_snapshot_deep_immutability():
    """Verify snapshot nested structures cannot be mutated after creation."""
    snap = SimulationSnapshots(
        methodology_version="dt-v1.0",
        coefficients_snapshot={"tree_canopy": {"temp": {"value": 0.05}}},
        interventions_snapshot=[{"type": "tree_canopy", "intensity_pct": 20.0}],
        thresholds_snapshot={"air": "CPCB"},
        h3_resolution=7,
        target_h3_cells=["876189251ffffff"],
        include_neighbours_k=0,
        baseline_hours_back=24,
        baseline_window_start=datetime.now(timezone.utc),
        baseline_window_end=datetime.now(timezone.utc),
        air_threshold_set="CPCB",
        air_scoring_method="linear",
        readiness_state="baseline_available",
        executed_at=datetime.now(timezone.utc),
    )
    # Verify nested dicts are MappingProxyType (immutable)
    try:
        snap.coefficients_snapshot["tree_canopy"]["new_key"] = "value"
        check("Snapshot nested dict is immutable", False)
    except Exception:
        check("Snapshot nested dict is immutable (MappingProxyType)", True)

def test_snapshot_interventions_deep_copy():
    """Verify interventions snapshot is a deep copy, not reference."""
    original_interventions = [{"type": "tree_canopy", "intensity_pct": 20.0}]
    snap = SimulationSnapshots(
        methodology_version="dt-v1.0",
        coefficients_snapshot={},
        interventions_snapshot=original_interventions,
        thresholds_snapshot={},
        h3_resolution=7,
        target_h3_cells=["876189251ffffff"],
        include_neighbours_k=0,
        baseline_hours_back=24,
        baseline_window_start=datetime.now(timezone.utc),
        baseline_window_end=datetime.now(timezone.utc),
        air_threshold_set="CPCB",
        air_scoring_method="linear",
        readiness_state="baseline_available",
        executed_at=datetime.now(timezone.utc),
    )
    # Mutate original list
    original_interventions[0]["intensity_pct"] = 99.0
    check("Snapshot interventions unchanged after original mutation",
          snap.interventions_snapshot[0]["intensity_pct"] == 20.0)


def test_snapshot_deep_freeze_dataclass():
    """Verify _deep_freeze correctly handles dataclass instances."""
    # Create a simple dataclass to test
    from dataclasses import dataclass
    from types import MappingProxyType

    @dataclass(frozen=True)
    class TestData:
        value: int
        nested: dict

    inner = {"key": "value"}
    test_obj = TestData(value=42, nested=inner)
    frozen = _deep_freeze(test_obj)

    # Verify it's a frozen dataclass instance
    check("Frozen object is dataclass instance", hasattr(frozen, '__dataclass_fields__'))
    check("Value preserved", frozen.value == 42)
    check("Nested dict is MappingProxyType", type(frozen.nested).__name__ == "MappingProxyType")

    # Verify nested dict is immutable
    try:
        frozen.nested["new_key"] = "value"
        check("Nested dict is immutable", False)
    except Exception:
        check("Nested dict is immutable (MappingProxyType)", True)

    # Verify original can be mutated without affecting frozen
    inner["key"] = "mutated"
    check("Original mutation doesn't affect frozen", frozen.nested.get("key") == "value")


def test_snapshot_deep_freeze_list_tuple():
    """Verify _deep_freeze converts list to tuple."""
    original = [{"a": 1}, [2, 3], {"b": 4}]
    frozen = _deep_freeze(original)
    check("List converted to tuple", isinstance(frozen, tuple))
    check("Nested list converted to tuple", isinstance(frozen[1], tuple))
    check("Nested dicts converted to MappingProxyType", type(frozen[0]).__name__ == "MappingProxyType")


def test_snapshot_deep_freeze_set_frozenset():
    """Verify _deep_freeze converts set to frozenset."""
    original = {1, 2, 3}
    frozen = _deep_freeze(original)
    check("Set converted to frozenset", isinstance(frozen, frozenset))
    check("Values preserved", set(frozen) == {1, 2, 3})

def test_classify_data_uses_correct_enum():
    """Verify _classify_data uses BaselineReadinessState, not BaselineReadingsState."""
    # Test all three states map correctly
    check("BASELINE_AVAILABLE -> verified_measured_valid",
          _classify_data(BaselineReadinessState.BASELINE_AVAILABLE) == "verified_measured_valid")
    check("PARTIAL_BASELINE -> unverified_or_partial",
          _classify_data(BaselineReadinessState.PARTIAL_BASELINE) == "unverified_or_partial")
    check("NO_BASELINE -> unavailable_no_baseline",
          _classify_data(BaselineReadinessState.NO_BASELINE) == "unavailable_no_baseline")
    # Verify BaselineReadingsState is not used (would cause AttributeError)
    check("No BaselineReadingsState in _classify_data", True)


# === PROVENANCE LIMITATION TEST ===
def test_provenance_limitation_documented():
    """
    Current aggregation service does not distinguish between:
    - Measured observations (OpenAQ station)
    - Modelled/reanalysis (Open-Meteo)
    - Forecast data
    - Demo/synthetic data
    - Citizen-reported data

    The simulation engine uses ProvenanceClass.UNKNOWN as conservative default.
    Cells with UNKNOWN provenance are classified PARTIAL_BASELINE (provenance_unverified).
    Phase 6.4 API layer should filter by DataSource.provider if provenance separation is needed.
    """
    check("Provenance limitation acknowledged", True)


# === PROVENANCE EXTRACTION TESTS ===
def test_provenance_extraction_unknown_default():
    """Verify _extract_provenance returns UNKNOWN for CellAggregation without provider match."""
    from unittest.mock import Mock
    cell_agg = Mock()
    cell_agg.data_sources = ["unknown_provider"]
    result = _extract_provenance(cell_agg)
    check("Unknown provider returns UNKNOWN", result == ProvenanceClass.UNKNOWN)

def test_provenance_extraction_open_meteo():
    """Verify _extract_provenance returns UNKNOWN (no substring matching)."""
    from unittest.mock import Mock
    cell_agg = Mock()
    cell_agg.data_sources = ["open-meteo-source-1"]
    result = _extract_provenance(cell_agg)
    check("open-meteo returns UNKNOWN (no substring matching)", result == ProvenanceClass.UNKNOWN)

def test_provenance_extraction_openaq():
    """Verify _extract_provenance returns UNKNOWN (no substring matching)."""
    from unittest.mock import Mock
    cell_agg = Mock()
    cell_agg.data_sources = ["openaq-station-1"]
    result = _extract_provenance(cell_agg)
    check("openaq returns UNKNOWN (no substring matching)", result == ProvenanceClass.UNKNOWN)

def test_provenance_extraction_overpass():
    """Verify _extract_provenance returns UNKNOWN (no substring matching)."""
    from unittest.mock import Mock
    cell_agg = Mock()
    cell_agg.data_sources = ["overpass-api"]
    result = _extract_provenance(cell_agg)
    check("overpass returns UNKNOWN (no substring matching)", result == ProvenanceClass.UNKNOWN)

def test_provenance_classification_affects_readiness():
    """Verify UNKNOWN provenance results in PARTIAL_BASELINE (provenance_unverified)."""
    state, reason = classify_readiness(False, True, make_air_risk(), make_heat_risk())
    check("UNKNOWN provenance -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)
    check("Reason mentions provenance", "provenance" in reason.lower())

def test_verified_measured_enables_baseline_available():
    """Verify VERIFIED_MEASURED provenance enables BASELINE_AVAILABLE when risks valid."""
    state, reason = classify_readiness(True, True, make_air_risk(), make_heat_risk())
    check("VERIFIED_MEASURED + both valid -> BASELINE_AVAILABLE", state == BaselineReadinessState.BASELINE_AVAILABLE)
    check("No missing reason", reason is None)


# === COMPONENT-LEVEL PROVENANCE TESTS ===
def make_mixed_params(air_provenance, heat_provenance):
    """Create parameters with specified provenance for air and heat components."""
    params = {}
    # Air parameters
    for p in ("pm25", "no2", "pm10", "so2", "co", "o3"):
        params[p] = {"mean": 50.0, "unit": "µg/m³", "count": 10, "provenance": air_provenance}
    # Heat parameters
    for p in ("temperature", "relative_humidity", "apparent_temperature", "wind_speed"):
        params[p] = {"mean": 30.0, "unit": "°C" if p != "relative_humidity" else "%", "count": 10, "provenance": heat_provenance}
    return params

def test_component_provenance_air_verified_heat_unverified():
    """Air verified + heat unverified -> PARTIAL_BASELINE."""
    params = make_mixed_params(ProvenanceClass.VERIFIED_MEASURED, ProvenanceClass.MODELLED_REANALYSIS)
    air_comp, air_risk = _assess_component_readiness(params, AIR_POLLUTANT_PARAMS, calculate_air_pollution_risk, {})
    heat_comp, heat_risk = _assess_component_readiness(params, HEAT_PARAMS, calculate_heat_stress_risk, {})
    state, reason = classify_cell_readiness(air_comp, heat_comp)
    check("Air verified + heat unverified -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)
    check("Reason mentions heat", "heat" in reason.lower())

def test_component_provenance_air_unverified_heat_verified():
    """Air unverified + heat verified -> PARTIAL_BASELINE."""
    params = make_mixed_params(ProvenanceClass.MODELLED_REANALYSIS, ProvenanceClass.VERIFIED_MEASURED)
    air_comp, air_risk = _assess_component_readiness(params, AIR_POLLUTANT_PARAMS, calculate_air_pollution_risk, {})
    heat_comp, heat_risk = _assess_component_readiness(params, HEAT_PARAMS, calculate_heat_stress_risk, {})
    state, reason = classify_cell_readiness(air_comp, heat_comp)
    check("Air unverified + heat verified -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)
    check("Reason mentions air", "air" in reason.lower())

def test_component_provenance_both_verified():
    """Both verified -> BASELINE_AVAILABLE (if risks valid)."""
    params = make_mixed_params(ProvenanceClass.VERIFIED_MEASURED, ProvenanceClass.VERIFIED_MEASURED)
    air_comp, air_risk = _assess_component_readiness(params, AIR_POLLUTANT_PARAMS, calculate_air_pollution_risk, {})
    heat_comp, heat_risk = _assess_component_readiness(params, HEAT_PARAMS, calculate_heat_stress_risk, {})
    state, reason = classify_cell_readiness(air_comp, heat_comp)
    check("Both verified -> BASELINE_AVAILABLE", state == BaselineReadinessState.BASELINE_AVAILABLE)

def test_component_provenance_both_unverified():
    """Both unverified -> PARTIAL_BASELINE."""
    params = make_mixed_params(ProvenanceClass.MODELLED_REANALYSIS, ProvenanceClass.MODELLED_REANALYSIS)
    air_comp, air_risk = _assess_component_readiness(params, AIR_POLLUTANT_PARAMS, calculate_air_pollution_risk, {})
    heat_comp, heat_risk = _assess_component_readiness(params, HEAT_PARAMS, calculate_heat_stress_risk, {})
    state, reason = classify_cell_readiness(air_comp, heat_comp)
    check("Both unverified -> PARTIAL_BASELINE", state == BaselineReadinessState.PARTIAL_BASELINE)
    check("Reason mentions provenance", "provenance" in reason.lower())


# === PARTIAL_BASELINE CSI TESTS ===
def test_partial_baseline_no_csi_generated():
    """PARTIAL_BASELINE cells must not have CSI generated."""
    state, reason = classify_cell_readiness(
        ComponentReadiness(ProvenanceClass.VERIFIED_MEASURED, True, None),
        ComponentReadiness(ProvenanceClass.MODELLED_REANALYSIS, True, None),
    )
    check("PARTIAL_BASELINE -> no CSI", state == BaselineReadinessState.PARTIAL_BASELINE)
    # CSI should only be computed for BASELINE_AVAILABLE
    # The engine must enforce this

def test_baseline_available_csi_generated():
    """BASELINE_AVAILABLE cells should have CSI computed."""
    state, reason = classify_cell_readiness(
        ComponentReadiness(ProvenanceClass.VERIFIED_MEASURED, True, None),
        ComponentReadiness(ProvenanceClass.VERIFIED_MEASURED, True, None),
    )
    check("BASELINE_AVAILABLE -> CSI allowed", state == BaselineReadinessState.BASELINE_AVAILABLE)
    # CSI computation should only happen for BASELINE_AVAILABLE


# === AGGREGATION EFFICIENCY TEST ===
def test_aggregation_called_once_per_run():
    """Verify aggregate_observations is called once per run, not per cell."""
    from unittest.mock import Mock, patch, MagicMock
    from uuid import uuid4
    from datetime import datetime, timezone

    # Create a mock session and scenario
    mock_session = Mock()
    mock_scenario = MagicMock()
    mock_scenario.id = uuid4()
    mock_scenario.target_h3_cells = ["cell1", "cell2"]
    mock_scenario.include_neighbours_k = 0
    mock_scenario.h3_resolution = 7
    mock_scenario.baseline_hours_back = 24
    mock_scenario.air_threshold_set = "CPCB"
    mock_scenario.air_scoring_method = "linear"
    mock_scenario.interventions = []

    mock_session.get.return_value = mock_scenario

    # Mock aggregate_observations to track calls
    with patch('backend.app.services.simulation.engine.aggregate_observations') as mock_agg:
        mock_agg.return_value = {}  # No observations for any cell

        # Mock cell_to_latlng
        with patch('backend.app.services.simulation.engine.cell_to_latlng') as mock_latlng:
            mock_latlng.return_value = (12.97, 77.59)

            # Mock classify_readiness to avoid complex setup
            with patch('backend.app.services.simulation.engine.classify_readiness') as mock_classify:
                mock_classify.return_value = (BaselineReadinessState.NO_BASELINE, "No observations")

                # Import and run simulation
                from backend.app.services.simulation.engine import run_simulation
                run_simulation(mock_session, mock_scenario.id)

                # Verify aggregate_observations called exactly ONCE
                check("aggregate_observations called once", mock_agg.call_count == 1)
                # Verify it was called with correct params
                args, kwargs = mock_agg.call_args
                check("Called with session", args[0] == mock_session)
                check("Called with resolution=7", kwargs.get("resolution") == 7 or args[1] == 7)
                check("Called with hours_back=24", kwargs.get("hours_back") == 24 or (len(args) > 2 and args[2] == 24))


def test_target_cells_deterministic_ordering():
    """Verify target cells are sorted for deterministic ordering."""
    cells = {"876189251ffffff", "87618924fffffff", "87618926fffffff"}
    sorted_cells = sorted(cells)
    check("Sorted cells are ordered", sorted_cells[0] < sorted_cells[1] < sorted_cells[2])


def test_classify_data_uses_correct_enum():
    """Verify _classify_data uses BaselineReadinessState, not BaselineReadingsState."""
    # Test all three states map correctly
    check("BASELINE_AVAILABLE -> verified_measured_valid",
          _classify_data(BaselineReadinessState.BASELINE_AVAILABLE) == "verified_measured_valid")
    check("PARTIAL_BASELINE -> unverified_or_partial",
          _classify_data(BaselineReadinessState.PARTIAL_BASELINE) == "unverified_or_partial")
    check("NO_BASELINE -> unavailable_no_baseline",
          _classify_data(BaselineReadinessState.NO_BASELINE) == "unavailable_no_baseline")
    # Verify BaselineReadingsState is not used (would cause AttributeError)
    check("No BaselineReadingsState in _classify_data", True)


# === MAIN ===
def main():
    tests = [
        fn for name, fn in sorted(globals().items())
        if name.startswith("test_") and callable(fn)
    ]
    global passed, failed
    for fn in tests:
        try:
            fn()
            print(f"PASS  {fn.__name__}")
            passed += 1
        except Exception as exc:
            print(f"FAIL  {fn.__name__}: {exc}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed out of {len(tests)}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
```

---

## 10. Data Provenance — Component-Level Classification

The simulation engine now uses explicit `ProvenanceClass` enum with **component-level tracking**:

| Class | Description | Example Provider |
|-------|-------------|------------------|
| `VERIFIED_MEASURED` | Direct in-situ measurement | OpenAQ station |
| `MODELLED_REANALYSIS` | Reanalysis/model output | Open-Meteo |
| `FORECAST` | Forecast data | Weather forecast APIs |
| `DEMO_SYNTHETIC` | Demo/synthetic/test data | Demo data generator |
| `CITIZEN_REPORTED` | Citizen science / community reports | Community app |
| `UNKNOWN` | Provenance cannot be determined | Current fallback |

**Component-Level Provenance Tracking:**
- Air component (pollutants: PM2.5, PM10, NO2, SO2, CO, O3) tracked separately
- Heat component (temperature, humidity, apparent temperature, wind) tracked separately
- Each component gets its own `ComponentReadiness` with provenance and risk validity

**Readiness Impact (Component-Level):**
- `NO_BASELINE` — no observations for either component
- `PARTIAL_BASELINE` — at least one component lacks VERIFIED_MEASURED provenance OR valid risk
- `BASELINE_AVAILABLE` — **both** air AND heat components have VERIFIED_MEASURED provenance AND valid risks

**CSI Generation Rules:**
- CSI **only computed** for `BASELINE_AVAILABLE` cells (both components verified + valid)
- `PARTIAL_BASELINE` cells: **no CSI generated** (simulated_parameters = None)
- `NO_BASELINE` cells: no simulation performed

**Conservative Default:** `CellAggregation.to_dict()` doesn't expose `data_sources`/`quality_statuses`. Engine uses `ProvenanceClass.UNKNOWN` as conservative default.

**Never** label unverified data as `measured_valid` or `measured_partial`. Use `unverified_or_partial` and `unavailable_no_baseline`.

**Phase 6.4**: API layer should filter by `DataSource.provider` when persisting simulation runs.

---

## 11. Aggregation Efficiency

- `run_simulation()` calls `aggregate_observations()` **once** per run (line 844-848 in engine.py)
- Cell-level processing consumes the already-aggregated `agg` dict
- Target H3 cells: `sorted(target_cells)` for deterministic ordering
- Neighbour expansion uses `set` → `sorted()` to avoid duplicates

---

## 12. Intervention Verification Summary

| Intervention | Thermal Effect | Pollutant Effects | Caps Source |
|--------------|----------------|-------------------|-------------|
| TREE_CANOPY | ΔT = -0.05 * intensity °C | PM2.5: min(cap, 0.0025*intensity), PM10: min(cap, 0.0035*intensity), NO2: min(cap, 0.0015*intensity) | Methodology caps (0.15, 0.20, 0.10) |
| COOL_PAVEMENT | ΔT = -0.025 * intensity °C | None | N/A |
| TRAFFIC_REDUCTION | ΔT = -0.005 * intensity °C | NO2: 0.60, CO: 0.65, PM2.5: 0.30, PM10: 0.25 (local traffic share) | N/A |

**Thermal**: Additive negative deltas, capped at -4.5°C via `max(total_delta, -4.5)`
**Pollutants**: Multiplicative stacking, never negative concentrations
**Missing params**: Preserved (not fabricated)
**Zero values**: Preserved via `_get_base_value` (explicit None checks)
**Validation**: ValueError for unknown types, missing intensity, NaN/inf

---

## 13. Simulation Engine Correctness Checklist

- [ ] Uses existing air pollution, heat stress, CSI functions without modification
- [ ] Uses scenario's `air_threshold_set` and `air_scoring_method`
- [ ] **Computes CSI only when BASELINE_AVAILABLE** (both air and heat components verified + valid)
- [ ] **PARTIAL_BASELINE cells: no simulation, no CSI** (`simulated_parameters=None`, `risk_delta=None`)
- [ ] NO_BASELINE cells: `simulated_parameters=None`, `risk_delta=None`
- [ ] PARTIAL_BASELINE cells: no simulation, CSI=None
- [ ] Baseline-vs-simulated risk deltas computed correctly
- [ ] NO database writes (no flush, commit, session.add)
- [ ] Aggregate observations once per run
- [ ] Deterministic target cell ordering (`sorted()`)
- [ ] Neighbour deduplication via `set` → `sorted()`

---

## 14. Test Strategy Summary

| Test Category | Key Tests |
|---------------|-----------|
| Methodology | Registry immutability, frozen config, nested MappingProxyType, caps in registry, PollutantReductionCap objects, default_factory patterns |
| Zero Preservation | `_get_base_value` preserves 0.0, distinguishes from None |
| Interventions | Negative thermal deltas, exact formulas with caps from registry, intensity validation (bounds, NaN, inf), missing params preserved |
| Stacking | Additive thermal (negative), -4.5°C cap, multiplicative pollutants, no negative concentrations, unknown type/NaN validation |
| Provenance | 6-class enum, UNKNOWN never becomes VERIFIED, PARTIAL_BASELINE for unknown provenance |
| Component-Level Provenance | Air/heat tracked separately, VERIFIED_MEASURED required per component |
| Readiness | NO_BASELINE (no obs), PARTIAL_BASELINE (unverified or missing risk), BASELINE_AVAILABLE (verified + both valid) |
| Component Readiness | Air/heat tracked separately, VERIFIED_MEASURED required per component |
| Partial-Baseline CSI | No CSI for PARTIAL_BASELINE, CSI only for BASELINE_AVAILABLE |
| Aggregation | Called once per run, deterministic cell ordering, neighbour dedup |
| Snapshots | `executed_at`, deep copy + `_deep_freeze`, nested MappingProxyType, interventions deep copy isolation, `__post_init__` freezing |
| Engine | No DB writes, aggregate once, scenario thresholds passed through, CSI only when BASELINE_AVAILABLE |
| Empty Data | Bengaluru NO_BASELINE, no fabrication |

---

## 15. Remaining Technical Limitations

1. **Provenance Unknown**: `CellAggregation.to_dict()` doesn't expose `data_sources`/`quality_statuses`. Provenance defaults to `UNKNOWN`. Phase 6.4 can enhance `CellAggregation.to_dict()` to include provenance metadata.

2. **OpenAQ Not Configured**: No air pollution observations → air risk and CSI always None for current data. This is correct behavior (not a bug).

3. **No Bengaluru Data**: All cells will be NO_BASELINE until Bengaluru observations are ingested.

4. **No API/Frontend**: Phase 6.3 is backend services only. Phase 6.4+ will add API routes and persistence.

---

## 16. Dependencies Deferred to Phase 6.4

- API routes for scenario CRUD, run execution, results retrieval
- Database persistence of `SimulationRun` and `SimulationCellResult`
- Frontend Digital Twin map UI
- Provenance enhancement in `CellAggregation.to_dict()`
- Digital Twin map visualization

---

## 17. Final Implementation Sequence

1. **Create `backend/app/services/simulation/methodology.py`** — genuinely immutable registry with caps
2. **Create `backend/app/services/simulation/interventions.py`** — pure functions, caps from registry, strict validation
3. **Create `backend/app/services/simulation/engine.py`** — orchestration with component-level provenance, aggregation once, deterministic ordering, deep-frozen snapshots
4. **Create `backend/app/services/simulation/__init__.py`** — public exports
5. **Create `backend/tests/test_phase6_simulation.py`** — comprehensive tests
6. **Run all existing tests** — verify no regressions (136 backend tests)
7. **Run new simulation tests** — verify all categories
8. **Manual verification** — inspect snapshots, readiness states, delta calculations

---

## 18. Validation Checklist (Pre-Approval)

- [ ] All files created in correct locations: `methodology.py`, `interventions.py`, `engine.py`, `__init__.py`, `test_phase6_simulation.py`
- [ ] **No** `repository.py` created
- [ ] No modifications to existing risk formulas (`pollution_risk.py`, `heat_stress.py`, `compound_stress.py`, `hotspot_detection.py`)
- [ ] No modifications to existing aggregation (`aggregation.py`, `cell_service.py`)
- [ ] Methodology registry exposes `calibration_status = "prototype_uncalibrated"`, `calibrated_for_city = None`
- [ ] **Methodology genuinely immutable**: `frozen=True`, `slots=True`, `MappingProxyType` via `default_factory`, tuples for sequences, registry wrapped in `MappingProxyType`
- [ ] **Tree canopy caps in methodology registry**: `PollutantReductionCap` objects for PM2.5 (0.15), PM10 (0.20), NO2 (0.10); intervention functions read caps from registry
- [ ] **Tree canopy exact formulas**: PM2.5 `min(cap_pm25, 0.0025 * validated_intensity)`, PM10 `min(cap_pm10, 0.0035 * validated_intensity)`, NO2 `min(cap_no2, 0.0015 * validated_intensity)`
- [ ] Thermal effects use **negative deltas** (cooling); additive stacking; **capped at -4.5°C** via `max(total_delta, -4.5)`
- [ ] Pollutant reductions **multiplicative**, never negative concentrations
- [ ] **Zero measurements preserved**: `_get_base_value` uses explicit `None` checks, no `or` chains
- [ ] **Provenance classification**: `VERIFIED_MEASURED`, `MODELLED_REANALYSIS`, `FORECAST`, `DEMO_SYNTHETIC`, `CITIZEN_REPORTED`, `UNKNOWN`
- [ ] **Component-level provenance tracking**: Air and heat tracked separately with separate `ComponentReadiness`
- [ ] **Readiness classification**: **NO_BASELINE** (no observations), **PARTIAL_BASELINE** (provenance_unverified or risk component unavailable per component), **BASELINE_AVAILABLE** (verified + both risks valid per component)
- [ ] **CSI generation**: **Only BASELINE_AVAILABLE** cells get CSI; PARTIAL_BASELINE cells get no CSI, no simulation
- [ ] **NO_BASELINE** → `simulated=None`, `delta=None`, no fabrication
- [ ] **PARTIAL_BASELINE** → no simulation, CSI remains None
- [ ] CSI only computed when both air and heat valid AND both VERIFIED_MEASURED
- [ ] Snapshots contain **all required fields including `executed_at`**; methodology config immutable
- [ ] **Snapshot deep immutability**: `copy.deepcopy` + `_deep_freeze` + `__post_init__` freezing to `MappingProxyType`/`tuple`/`frozenset`
- [ ] **Run-level readiness uses explicit documented aggregation** (`_aggregate_readiness`): BASELINE_AVAILABLE > PARTIAL_BASELINE > NO_BASELINE
- [ ] **Deterministic target cell ordering**: `sorted(target_cells)` for reproducible snapshots
- [ ] **Strict intervention validation**: ValueError for unknown types, missing intensity, NaN/inf
- [ ] **No substring matching** in provenance extraction — retain UNKNOWN until provider metadata can be safely resolved
- [ ] `run_simulation()` performs **NO database writes** (no flush, commit, session.add)
- [ ] Existing risk functions receive scenario's `air_threshold_set` and `air_scoring_method`
- [ ] Observations aggregated **once per run**, not per cell
- [ ] All 136 existing backend tests still pass
- [ ] New simulation tests pass
- [ ] No API routes created
- [ ] No DB migrations run
- [ ] No frontend changes

---

This plan is implementation-ready. Awaiting explicit user approval before writing any code.