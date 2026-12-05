"""Digital Twin Simulation Engine.

Main orchestration: baseline extraction → readiness classification →
intervention application → risk recalculation → delta computation →
reproducibility snapshots.

Read-only baseline extraction only — no database writes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from ..aggregation import aggregate_observations
from ..geospatial.cell_service import AIR_POLLUTANT_PARAMS, HEAT_PARAMS
from ..geospatial.h3_service import cell_to_latlng, cell_to_geojson, get_neighbours
from ..risk.pollution_risk import calculate_air_pollution_risk
from ..risk.heat_stress import calculate_heat_stress_risk
from ..risk.compound_stress import calculate_csi
from .methodology import MethodologyVersion, get_methodology
from .interventions import stack_interventions

# Reuse the existing Phase 6.2 readiness enum so there is a single
# canonical definition across the codebase.
from backend.app.models.simulation import BaselineReadinessState  # noqa: E402


# Provenance classification
class ProvenanceClass(str, Enum):
    """Data provenance classification for baseline observations."""
    VERIFIED_MEASURED = "verified_measured"       # Direct in-situ measurement (e.g., OpenAQ station)
    MODELLED_REANALYSIS = "modelled_reanalysis"   # Reanalysis/model output (e.g., Open-Meteo)
    FORECAST = "forecast"                          # Forecast data
    DEMO_SYNTHETIC = "demo_synthetic"              # Demo/synthetic/test data
    CITIZEN_REPORTED = "citizen_reported"          # Citizen science / community reports
    UNKNOWN = "unknown"                            # Provenance cannot be determined


# Provider → Provenance mapping. Available for documentation and for use
# if provider-level metadata is exposed in the future. Does NOT assert that
# any observed data is measured unless the provider is known.
_PROVIDER_TO_PROVENANCE: Dict[str, ProvenanceClass] = {
    "openaq": ProvenanceClass.VERIFIED_MEASURED,
    "open-meteo": ProvenanceClass.MODELLED_REANALYSIS,
    "open-meteo-air-quality": ProvenanceClass.MODELLED_REANALYSIS,
    "overpass": ProvenanceClass.MODELLED_REANALYSIS,  # OSM context, not measurement
    "demo": ProvenanceClass.DEMO_SYNTHETIC,
    "citizen": ProvenanceClass.CITIZEN_REPORTED,
}


# Component-level readiness assessment
@dataclass(frozen=True, slots=True)
class ComponentReadiness:
    """Readiness assessment for a single risk component (air or heat)."""
    provenance: ProvenanceClass
    risk_valid: bool
    missing_reason: Optional[str]


@dataclass(frozen=True, slots=True)
class CellBaseline:
    """Baseline information for a single H3 cell.

    Contains air and heat component readiness separately, provenance
    information, available baseline values, and the relevant H3 cell
    identifier.
    """
    h3_index: str
    resolution: int
    centre_lat: float
    centre_lng: float
    baseline_parameters: Dict[str, Dict]
    air_component: ComponentReadiness
    heat_component: ComponentReadiness
    readiness_state: BaselineReadinessState
    air_pollution_risk: Optional[Dict]
    heat_stress_risk: Optional[Dict]
    compound_stress: Optional[Dict]
    provenance: ProvenanceClass
    missing_reason: Optional[str]


def _extract_provenance(cell_agg) -> ProvenanceClass:
    """Extract provenance class from CellAggregation using DataSource provider names.

    CellAggregation.data_sources holds source identifier strings. Each source
    ID is resolved via the CellAggregation.source_provider_map to its
    DataSource.provider name, which is then mapped through _PROVIDER_TO_PROVENANCE.

    Never infers provenance from a UUID or source ID alone — provider names
    are resolved through the DataSource foreign key relationship.
    Unknown providers remain UNKNOWN.
    Mixed or conflicting provenance follows a conservative policy (UNKNOWN).
    """
    provider_map = getattr(cell_agg, "source_provider_map", {}) or {}

    if not cell_agg.data_sources:
        return ProvenanceClass.UNKNOWN

    # Collect provenance for each source by resolving provider -> mapping
    provs: List[ProvenanceClass] = []
    for src_id in cell_agg.data_sources:
        provider = provider_map.get(src_id)
        if provider is None:
            # Source ID not found in DataSource → insufficient evidence
            return ProvenanceClass.UNKNOWN
        if provider not in _PROVIDER_TO_PROVENANCE:
            # Unknown provider → insufficient evidence
            return ProvenanceClass.UNKNOWN
        provs.append(_PROVIDER_TO_PROVENANCE[provider])

    # Conservative: all sources must agree on provenance
    first = provs[0]
    if all(p == first for p in provs):
        return first
    return ProvenanceClass.UNKNOWN


def _has_any_observations(parameters: Dict[str, Dict]) -> bool:
    """Check if any observations exist regardless of provenance."""
    return len(parameters) > 0


def _assess_component_readiness(
    parameters: Dict[str, Dict],
    param_set: set,
    risk_fn,
    risk_fn_kwargs: Dict,
) -> Tuple[ComponentReadiness, Optional[Dict]]:
    """Assess readiness and compute risk for a single component (air or heat).

    Conservative mixed-provenance policy: a component is classified as
    VERIFIED_MEASURED only when every parameter contributing to the
    component carries VERIFIED_MEASURED provenance. Any unknown, modelled,
    forecast, synthetic, or citizen-reported parameter makes the whole
    component unverified. Do not mark an entire component as verified
    merely because one parameter is measured.
    """
    obs = {p: d for p, d in parameters.items() if p.lower() in param_set}
    if not obs:
        return ComponentReadiness(
            provenance=ProvenanceClass.UNKNOWN,
            risk_valid=False,
            missing_reason="No observations for this component",
        ), None

    # Conservative: all parameters in the component must be verified for
    # the component provenance to be verified.
    all_verified = all(
        p.get("provenance") == ProvenanceClass.VERIFIED_MEASURED
        for p in obs.values()
    )
    provenance = ProvenanceClass.VERIFIED_MEASURED if all_verified else ProvenanceClass.UNKNOWN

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
    - PARTIAL_BASELINE: At least one component missing (no observations,
      unverified provenance, or invalid risk)
    - BASELINE_AVAILABLE: Both components have VERIFIED_MEASURED provenance
      AND valid risks

    Air and heat readiness are tracked separately. A cell may have the air
    component available but heat unavailable, yielding PARTIAL_BASELINE.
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


def extract_baseline_from_aggregations(
    agg: Dict[str, Dict],
    h3_index: str,
    resolution: int,
    air_threshold_set: str = "CPCB",
    air_scoring_method: str = "linear",
) -> CellBaseline:
    """Extract baseline information for one cell from already-aggregated data.

    Accepts pre-aggregated data so the caller can aggregate once per
    simulation run and then extract baselines per cell without repeating
    database queries.

    Parameters
    ----------
    agg: dict
        Output of aggregate_observations: {h3_cell: {param: CellAggregation}}.
    h3_index: str
        H3 cell index string.
    resolution: int
        H3 resolution integer.
    air_threshold_set: str
        Air pollution threshold set passed to the risk calculation.
    air_scoring_method: str
        Air pollution scoring method passed to the risk calculation.
    """
    centre_lat, centre_lng = cell_to_latlng(h3_index)

    param_aggs = agg.get(h3_index, {})
    has_any_obs = len(param_aggs) > 0

    if not has_any_obs:
        return CellBaseline(
            h3_index=h3_index,
            resolution=resolution,
            centre_lat=centre_lat,
            centre_lng=centre_lng,
            baseline_parameters={},
            air_component=ComponentReadiness(ProvenanceClass.UNKNOWN, False, "No observations"),
            heat_component=ComponentReadiness(ProvenanceClass.UNKNOWN, False, "No observations"),
            readiness_state=BaselineReadinessState.NO_BASELINE,
            air_pollution_risk=None,
            heat_stress_risk=None,
            compound_stress=None,
            provenance=ProvenanceClass.UNKNOWN,
            missing_reason="No environmental observations in this cell",
        )

    # Build parameters dict with provenance
    parameters: Dict[str, Dict] = {}
    for param_name, cell_agg in param_aggs.items():
        param_dict = cell_agg.to_dict()
        param_dict["provenance"] = _extract_provenance(cell_agg)
        parameters[param_name] = param_dict

    # Assess air component using SCENARIO thresholds/methods
    air_component, air_risk = _assess_component_readiness(
        parameters,
        AIR_POLLUTANT_PARAMS,
        calculate_air_pollution_risk,
        {"threshold_set": air_threshold_set, "scoring_method": air_scoring_method},
    )

    # Assess heat component
    heat_component, heat_risk = _assess_component_readiness(
        parameters,
        HEAT_PARAMS,
        calculate_heat_stress_risk,
        {},
    )

    # Classify overall cell readiness
    readiness, missing_reason = classify_cell_readiness(air_component, heat_component)

    # Cell-level provenance: verified only when both components are verified
    combined_provenance = ProvenanceClass.VERIFIED_MEASURED if (
        air_component.provenance == ProvenanceClass.VERIFIED_MEASURED
        and heat_component.provenance == ProvenanceClass.VERIFIED_MEASURED
    ) else ProvenanceClass.UNKNOWN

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
        air_component=air_component,
        heat_component=heat_component,
        readiness_state=readiness,
        air_pollution_risk=air_risk,
        heat_stress_risk=heat_risk,
        compound_stress=csi,
        provenance=combined_provenance,
        missing_reason=missing_reason,
    )


def compute_baseline_for_cell(
    session: Session,
    h3_index: str,
    resolution: int,
    hours_back: Optional[int] = None,
    air_threshold_set: str = "CPCB",
    air_scoring_method: str = "linear",
) -> CellBaseline:
    """Extract baseline parameters and compute risk for a single cell.

    Aggregates observations once for all cells (single query) and then
    extracts the baseline for this cell from the result.

    Parameters
    ----------
    session: SQLAlchemy session
    h3_index: H3 cell index string
    resolution: H3 resolution integer
    hours_back: Optional time window in hours
    air_threshold_set: Air threshold set for risk calculation
    air_scoring_method: Air scoring method for risk calculation
    """
    agg = aggregate_observations(
        session,
        resolution=resolution,
        hours_back=hours_back,
    )
    return extract_baseline_from_aggregations(
        agg,
        h3_index,
        resolution,
        air_threshold_set=air_threshold_set,
        air_scoring_method=air_scoring_method,
    )


def _make_no_baseline_cell(h3_index: str, resolution: int, reason: str) -> dict:
    return {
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
    """Explicit readiness aggregation rule.

    - If ANY cell is BASELINE_AVAILABLE → run is BASELINE_AVAILABLE
    - Else if ANY cell is PARTIAL_BASELINE → run is PARTIAL_BASELINE
    - Else → NO_BASELINE

    Preserves the most informative state for the run. Individual cell
    readiness states are preserved independently in cell_results.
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


@dataclass(frozen=True, slots=True)
class SimulationSnapshots:
    """Complete reproducibility snapshot for a SimulationRun.

    Nested mappings and collections are deep-frozen in __post_init__ so
    that even directly constructed instances are immutable.
    """
    methodology_version: str
    coefficients_snapshot: Mapping
    interventions_snapshot: Tuple
    thresholds_snapshot: Mapping
    h3_resolution: int
    target_h3_cells: Tuple
    include_neighbours_k: int
    baseline_hours_back: Optional[int]
    baseline_window_start: Optional[datetime]
    baseline_window_end: datetime
    air_threshold_set: str
    air_scoring_method: str
    readiness_state: str
    executed_at: datetime

    def __post_init__(self):
        from types import MappingProxyType

        object.__setattr__(self, "coefficients_snapshot", _deep_freeze(self.coefficients_snapshot))
        object.__setattr__(self, "interventions_snapshot", _deep_freeze(self.interventions_snapshot))
        object.__setattr__(self, "thresholds_snapshot", _deep_freeze(self.thresholds_snapshot))
        object.__setattr__(self, "target_h3_cells", _deep_freeze(self.target_h3_cells))


def _deep_freeze(obj):
    """Recursively convert to immutable structures for snapshot safety.

    dict → MappingProxyType, list → tuple, set → frozenset.
    """
    from types import MappingProxyType

    if isinstance(obj, dict):
        return MappingProxyType({k: _deep_freeze(v) for k, v in obj.items()})
    elif isinstance(obj, list):
        return tuple(_deep_freeze(v) for v in obj)
    elif isinstance(obj, set):
        return frozenset(_deep_freeze(v) for v in obj)
    return obj


def _deep_freeze_list(lst):
    """Deep freeze a list into a tuple of frozen elements."""
    return _deep_freeze(lst)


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
    """Build complete reproducibility snapshot with deep defensive copies.

    Returns a deeply frozen SimulationSnapshots so callers cannot mutate
    the recorded execution configuration.
    """
    methodology = get_methodology(methodology_version)

    snapshots = SimulationSnapshots(
        methodology_version=methodology_version.value,
        coefficients_snapshot=_deep_freeze({
            "tree_canopy": {
                k: {
                    "value": v.value,
                    "unit": v.unit,
                    "min_intensity": v.min_intensity,
                    "max_intensity": v.max_intensity,
                    "description": v.description,
                    "assumption": v.assumption,
                    "limitation": v.limitation,
                }
                for k, v in methodology.tree_canopy.items()
            },
            "cool_pavement": {
                k: {
                    "value": v.value,
                    "unit": v.unit,
                    "min_intensity": v.min_intensity,
                    "max_intensity": v.max_intensity,
                    "description": v.description,
                    "assumption": v.assumption,
                    "limitation": v.limitation,
                }
                for k, v in methodology.cool_pavement.items()
            },
            "traffic_reduction": {
                "temp_reduction_per_pct": {
                    "value": methodology.traffic_reduction["temp_reduction_per_pct"].value,
                    "unit": methodology.traffic_reduction["temp_reduction_per_pct"].unit,
                    "min_intensity": methodology.traffic_reduction["temp_reduction_per_pct"].min_intensity,
                    "max_intensity": methodology.traffic_reduction["temp_reduction_per_pct"].max_intensity,
                    "description": methodology.traffic_reduction["temp_reduction_per_pct"].description,
                    "assumption": methodology.traffic_reduction["temp_reduction_per_pct"].assumption,
                    "limitation": methodology.traffic_reduction["temp_reduction_per_pct"].limitation,
                },
                "local_traffic_share": {
                    k: {
                        "value": v.value,
                        "unit": v.unit,
                        "min_intensity": v.min_intensity,
                        "max_intensity": v.max_intensity,
                        "description": v.description,
                        "assumption": v.assumption,
                        "limitation": v.limitation,
                    }
                    for k, v in methodology.traffic_reduction["local_traffic_share"].items()
                },
            },
        }),
        interventions_snapshot=_deep_freeze_list(interventions),
        thresholds_snapshot=_deep_freeze({
            "air": air_threshold_set,
            "air_scoring_method": air_scoring_method,
            "heat": {
                "temperature": 35.0,
                "apparent_temperature": 35.0,
                "relative_humidity": 80.0,
            },
        }),
        h3_resolution=resolution,
        target_h3_cells=_deep_freeze_list(target_h3_cells),
        include_neighbours_k=include_neighbours_k,
        baseline_hours_back=hours_back,
        baseline_window_start=baseline_window_start,
        baseline_window_end=baseline_window_end,
        air_threshold_set=air_threshold_set,
        air_scoring_method=air_scoring_method,
        readiness_state=run_readiness_state.value,
        executed_at=datetime.now(timezone.utc),
    )
    return snapshots


def run_simulation(
    session: Session,
    scenario_id: str,
    methodology_version: MethodologyVersion = MethodologyVersion.DT_V1_0,
) -> dict:
    """Execute a full Digital Twin simulation for a scenario.

    This is a read-only operation that does NOT persist to the database.
    It returns per-cell results and reproducibility snapshots.

    Execution workflow:
    1. Load scenario with interventions
    2. Determine target cells (deterministic ordering)
    3. Determine baseline time window
    4. Aggregate observations ONCE for all target cells (efficiency)
    5. Process each cell: baseline extraction → readiness → intervention → risk recalculation
    6. Build immutable snapshots

    Parameters
    ----------
    session: SQLAlchemy session
    scenario_id: identifier of the simulation scenario
    methodology_version: Which methodology version to use

    Returns
    -------
    dict with keys:
        cell_results, snapshots, run_readiness_state
    """
    from backend.app.models.simulation import SimulationScenario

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
    include_neighbours_k = getattr(scenario, "include_neighbours_k", 0)
    if include_neighbours_k > 0:
        for cell in scenario.target_h3_cells:
            target_cells.update(get_neighbours(cell, include_neighbours_k))
    # SORT for deterministic ordering across runs
    target_cells = sorted(target_cells)

    # 3. Determine baseline time window
    baseline_window_end = datetime.now(timezone.utc)
    baseline_hours_back = getattr(scenario, "baseline_hours_back", None)
    baseline_window_start = None
    if baseline_hours_back:
        baseline_window_start = baseline_window_end - timedelta(hours=baseline_hours_back)

    # 4. Aggregate observations ONCE for all target cells (efficiency)
    agg = aggregate_observations(
        session,
        resolution=scenario.h3_resolution,
        hours_back=baseline_hours_back,
    )

    air_threshold_set = getattr(scenario, "air_threshold_set", "CPCB")
    air_scoring_method = getattr(scenario, "air_scoring_method", "linear")

    # 5. Process each cell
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
                h3_index, scenario.h3_resolution, "No environmental observations in this cell"
            ))
            continue

        # Build parameters dict with provenance
        parameters: Dict[str, Dict] = {}
        for param_name, cell_agg in param_aggs.items():
            param_dict = cell_agg.to_dict()
            param_dict["provenance"] = _extract_provenance(cell_agg)
            parameters[param_name] = param_dict

        # Assess air component using SCENARIO thresholds/methods
        air_component, air_risk = _assess_component_readiness(
            parameters,
            AIR_POLLUTANT_PARAMS,
            calculate_air_pollution_risk,
            {"threshold_set": air_threshold_set, "scoring_method": air_scoring_method},
        )

        # Assess heat component
        heat_component, heat_risk = _assess_component_readiness(
            parameters,
            HEAT_PARAMS,
            calculate_heat_stress_risk,
            {},
        )

        # Classify overall cell readiness
        readiness, missing_reason = classify_cell_readiness(air_component, heat_component)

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
            threshold_set=air_threshold_set,
            scoring_method=air_scoring_method,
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

    # 6. Build snapshots (with executed_at, deep frozen)
    snapshots = build_snapshots(
        methodology_version=methodology_version,
        interventions=interventions,
        resolution=scenario.h3_resolution,
        target_h3_cells=target_cells,
        include_neighbours_k=include_neighbours_k,
        hours_back=baseline_hours_back,
        air_threshold_set=air_threshold_set,
        air_scoring_method=air_scoring_method,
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


__all__ = [
    "ProvenanceClass",
    "BaselineReadinessState",
    "ComponentReadiness",
    "CellBaseline",
    "SimulationSnapshots",
    "_extract_provenance",
    "_assess_component_readiness",
    "classify_cell_readiness",
    "extract_baseline_from_aggregations",
    "compute_baseline_for_cell",
    "run_simulation",
    "_make_no_baseline_cell",
    "_aggregate_readiness",
    "_classify_data",
    "_build_snapshots",
    "_deep_freeze",
    "_deep_freeze_list",
]
