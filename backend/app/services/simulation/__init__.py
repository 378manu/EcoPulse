"""Digital Twin Simulation Engine service package.

Exports the main modules for the simulation engine:
- methodology: Versioned methodology registry
- interventions: Pure deterministic intervention functions
- engine: Simulation orchestration with baseline extraction, readiness
          classification, risk recalculation, and reproducibility snapshots
"""

from .methodology import (
    MethodologyVersion,
    InterventionCoefficient,
    PollutantReductionCap,
    MethodologyConfig,
    get_methodology,
    list_methodologies,
)

from .interventions import (
    InterventionResult,
    apply_tree_canopy,
    apply_cool_pavement,
    apply_traffic_reduction,
    stack_interventions,
)

from .engine import (
    ProvenanceClass,
    BaselineReadinessState,
    ComponentReadiness,
    CellBaseline,
    SimulationSnapshots,
    _extract_provenance,
    _assess_component_readiness,
    classify_cell_readiness,
    extract_baseline_from_aggregations,
    compute_baseline_for_cell,
    run_simulation,
    _make_no_baseline_cell,
    _aggregate_readiness,
    _classify_data,
    build_snapshots,
    _deep_freeze,
    _deep_freeze_list,
)

__all__ = [
    "MethodologyVersion",
    "InterventionCoefficient",
    "PollutantReductionCap",
    "MethodologyConfig",
    "get_methodology",
    "list_methodologies",
    "InterventionResult",
    "apply_tree_canopy",
    "apply_cool_pavement",
    "apply_traffic_reduction",
    "stack_interventions",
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
    "build_snapshots",
    "_deep_freeze",
    "_deep_freeze_list",
]
