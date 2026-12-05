"""API v1 simulation routes (Phase 6.4).

Mounted under ``/api/v1/simulation``.
Provides scenario CRUD, simulation execution, and result retrieval.

Workflow:
1. Create scenario with interventions
2. Run simulation (calls Phase 6.3 engine)
3. Persist run + cell results
4. Retrieve results
"""

from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.app.models import (
    SimulationScenario,
    SimulationIntervention,
    SimulationRun,
    SimulationCellResult,
)
from backend.app.schemas.simulation import (
    ScenarioCreate,
    ScenarioResponse,
    ScenarioUpdate,
    SimulationRunCreate,
    SimulationRunList,
    SimulationRunResponse,
    SimulationHistoryResponse,
    CellResultResponse,
)
from backend.app.services.simulation.engine import run_simulation
from backend.app.services.simulation.methodology import MethodologyVersion

router = APIRouter(tags=["simulation"])

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _scenario_to_response(scenario: SimulationScenario) -> ScenarioResponse:
    """Convert a SQLAlchemy SimulationScenario to a ScenarioResponse."""
    interventions = []
    if scenario.interventions:
        for iv in scenario.interventions:
            interventions.append(
                {
                    "id": str(iv.id),
                    "scenario_id": str(iv.scenario_id),
                    "intervention_type": iv.intervention_type.value,
                    "intensity_pct": iv.intensity_pct,
                    "parameters": iv.parameters,
                    "created_at": iv.created_at.isoformat() if iv.created_at else None,
                    "updated_at": iv.updated_at.isoformat() if iv.updated_at else None,
                }
            )
    return ScenarioResponse(
        id=str(scenario.id),
        name=scenario.name,
        description=scenario.description,
        city=scenario.city,
        h3_resolution=scenario.h3_resolution,
        target_h3_cells=scenario.target_h3_cells,
        status=scenario.status,
        user_profile_id=str(scenario.user_profile_id) if scenario.user_profile_id else None,
        interventions=interventions,
        created_at=scenario.created_at.isoformat() if scenario.created_at else None,
        updated_at=scenario.updated_at.isoformat() if scenario.updated_at else None,
    )


def _freeze_to_plain(obj):
    """Recursively convert MappingProxyType -> dict, tuple -> list."""
    if hasattr(obj, "items"):
        return {k: _freeze_to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_freeze_to_plain(v) for v in obj]
    return obj


def _snapshot_to_dict(snapshots) -> dict:
    """Convert SimulationSnapshots dataclass to a plain dict for JSONB storage.

    Datetime fields are kept as datetime objects since they are stored in
    dedicated datetime columns, not JSONB.
    """
    return {
        "methodology_version": snapshots.methodology_version,
        "coefficients_snapshot": _freeze_to_plain(snapshots.coefficients_snapshot),
        "interventions_snapshot": _freeze_to_plain(snapshots.interventions_snapshot),
        "thresholds_snapshot": _freeze_to_plain(snapshots.thresholds_snapshot),
        "h3_resolution": snapshots.h3_resolution,
        "target_h3_cells": _freeze_to_plain(snapshots.target_h3_cells),
        "include_neighbours_k": snapshots.include_neighbours_k,
        "baseline_hours_back": snapshots.baseline_hours_back,
        "baseline_window_start": snapshots.baseline_window_start,
        "baseline_window_end": snapshots.baseline_window_end,
        "air_threshold_set": snapshots.air_threshold_set,
        "air_scoring_method": snapshots.air_scoring_method,
        "readiness_state": snapshots.readiness_state,
        "executed_at": snapshots.executed_at,
    }


def _run_to_response(run: SimulationRun) -> SimulationRunResponse:
    """Convert a SQLAlchemy SimulationRun to a SimulationRunResponse."""
    cell_count = len(run.cell_results) if run.cell_results else 0
    return SimulationRunResponse(
        id=str(run.id),
        scenario_id=str(run.scenario_id),
        methodology_version=run.methodology_version,
        executed_at=run.executed_at.isoformat() if run.executed_at else None,
        readiness_state=run.readiness_state,
        summary_metrics=run.summary_metrics,
        cell_count=cell_count,
        created_at=run.created_at.isoformat() if run.created_at else None,
        updated_at=run.updated_at.isoformat() if run.updated_at else None,
    )


def _cell_result_to_response(result: SimulationCellResult) -> CellResultResponse:
    """Convert a SQLAlchemy SimulationCellResult to a CellResultResponse."""
    return CellResultResponse(
        h3_index=result.h3_index,
        resolution=result.resolution,
        readiness_state=result.readiness_state,
        missing_reason=result.missing_reason,
        data_classification=result.data_classification,
        baseline_parameters=result.baseline_parameters,
        simulated_parameters=result.simulated_parameters,
        baseline_risk=result.baseline_risk,
        simulated_risk=result.simulated_risk,
        risk_delta=result.risk_delta,
    )


# ---------------------------------------------------------------------------
# Scenario endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/scenarios",
    response_model=ScenarioResponse,
    summary="Create a new simulation scenario with interventions",
)
def create_scenario(
    scenario_data: ScenarioCreate,
    db: Session = Depends(get_db),
):
    """Create a simulation scenario with its interventions."""
    # Create scenario
    scenario = SimulationScenario(
        name=scenario_data.name,
        description=scenario_data.description,
        city=scenario_data.city or "Bengaluru",
        h3_resolution=scenario_data.h3_resolution or 7,
        target_h3_cells=scenario_data.target_h3_cells or [],
        status="DRAFT",
    )
    db.add(scenario)
    db.flush()

    # Create interventions
    if scenario_data.interventions:
        for iv_data in scenario_data.interventions:
            intervention = SimulationIntervention(
                scenario_id=scenario.id,
                intervention_type=iv_data.intervention_type.value,
                intensity_pct=iv_data.intensity_pct or 0.0,
                parameters=iv_data.parameters or {},
            )
            db.add(intervention)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to create scenario")

    db.refresh(scenario)

    # Load interventions for response
    scenario.interventions = db.scalars(
        select(SimulationIntervention).where(
            SimulationIntervention.scenario_id == scenario.id
        )
    ).all()

    return _scenario_to_response(scenario)


@router.get(
    "/scenarios",
    response_model=list[ScenarioResponse],
    summary="List simulation scenarios",
)
def list_scenarios(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Return paginated list of simulation scenarios."""
    stmt = select(SimulationScenario)
    if status:
        stmt = stmt.where(SimulationScenario.status == status)
    stmt = stmt.offset(skip).limit(limit)
    scenarios = db.scalars(stmt).all()
    return [_scenario_to_response(s) for s in scenarios]


@router.get(
    "/scenarios/{scenario_id}",
    response_model=ScenarioResponse,
    summary="Get simulation scenario details",
)
def get_scenario(
    scenario_id: str,
    db: Session = Depends(get_db),
):
    """Return a single scenario with its interventions."""
    try:
        uid = UUID(scenario_id)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid scenario ID: {scenario_id}")

    scenario = db.get(SimulationScenario, uid)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")

    scenario.interventions = db.scalars(
        select(SimulationIntervention).where(
            SimulationIntervention.scenario_id == scenario.id
        )
    ).all()

    return _scenario_to_response(scenario)


# ---------------------------------------------------------------------------
# Simulation run endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/scenarios/{scenario_id}/run",
    response_model=SimulationRunResponse,
    summary="Execute a simulation for a scenario",
)
def run_scenario(
    scenario_id: str,
    db: Session = Depends(get_db),
):
    """Execute a simulation run for the given scenario.

    Workflow:
    1. Validate scenario exists
    2. Call Phase 6.3 engine (run_simulation)
    3. Persist run + cell results in one transaction
    4. Return run metadata
    """
    try:
        uid = UUID(scenario_id)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid scenario ID: {scenario_id}")

    # 1. Validate scenario
    scenario = db.get(SimulationScenario, uid)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")

    # 2. Call Phase 6.3 engine
    try:
        engine_result = run_simulation(
            session=db,
            scenario_id=str(scenario.id),
            methodology_version=MethodologyVersion.DT_V1_0,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Simulation engine failed: %s", e)
        raise HTTPException(status_code=500, detail="Simulation engine failed")

    # 3. Persist run + cell results
    snapshot = engine_result["snapshots"]
    snapshot_dict = _snapshot_to_dict(snapshot)

    run = SimulationRun(
        scenario_id=uid,
        methodology_version=snapshot_dict["methodology_version"],
        coefficients_snapshot=snapshot_dict["coefficients_snapshot"],
        interventions_snapshot=snapshot_dict["interventions_snapshot"],
        thresholds_snapshot=snapshot_dict["thresholds_snapshot"],
        h3_resolution=snapshot_dict["h3_resolution"],
        target_h3_cells=snapshot_dict["target_h3_cells"],
        include_neighbours_k=snapshot_dict["include_neighbours_k"],
        baseline_hours_back=snapshot_dict["baseline_hours_back"],
        baseline_window_start=snapshot_dict["baseline_window_start"],
        baseline_window_end=snapshot_dict["baseline_window_end"],
        air_threshold_set=snapshot_dict["air_threshold_set"],
        air_scoring_method=snapshot_dict["air_scoring_method"],
        readiness_state=engine_result["run_readiness_state"],
        summary_metrics={
            "total_cells": len(engine_result["cell_results"]),
            "readiness_breakdown": {
                "baseline_available": sum(
                    1 for c in engine_result["cell_results"]
                    if c["readiness_state"].value == "baseline_available"
                ),
                "partial_baseline": sum(
                    1 for c in engine_result["cell_results"]
                    if c["readiness_state"].value == "partial_baseline"
                ),
                "no_baseline": sum(
                    1 for c in engine_result["cell_results"]
                    if c["readiness_state"].value == "no_baseline"
                ),
            },
        },
    )
    db.add(run)
    db.flush()

    # Persist cell results
    for cell in engine_result["cell_results"]:
        cell_result = SimulationCellResult(
            run_id=run.id,
            h3_index=cell["h3_index"],
            resolution=cell["resolution"],
            readiness_state=cell["readiness_state"],
            missing_reason=cell.get("missing_reason"),
            data_classification=cell["data_classification"],
            baseline_parameters=cell["baseline_parameters"],
            simulated_parameters=cell["simulated_parameters"],
            baseline_risk=cell["baseline_risk"],
            simulated_risk=cell["simulated_risk"],
            risk_delta=cell["risk_delta"],
        )
        db.add(cell_result)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to persist simulation run")

    db.refresh(run)

    # Load cell results for response
    run.cell_results = db.scalars(
        select(SimulationCellResult).where(
            SimulationCellResult.run_id == run.id
        )
    ).all()

    return _run_to_response(run)


@router.get(
    "/scenarios/{scenario_id}/runs",
    response_model=SimulationRunList,
    summary="List simulation runs for a scenario",
)
def list_scenario_runs(
    scenario_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Return paginated list of runs for the given scenario."""
    try:
        uid = UUID(scenario_id)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid scenario ID: {scenario_id}")

    scenario = db.get(SimulationScenario, uid)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")

    total = db.scalar(
        select(func.count(SimulationRun.id)).where(SimulationRun.scenario_id == uid)
    )

    stmt = select(SimulationRun).where(SimulationRun.scenario_id == uid)
    stmt = stmt.offset(skip).limit(limit).order_by(SimulationRun.executed_at.desc())
    runs = db.scalars(stmt).all()

    return SimulationRunList(
        runs=[_run_to_response(r) for r in runs],
        total=total if total is not None else 0,
        limit=limit,
        offset=skip,
    )


@router.get(
    "/runs/{run_id}",
    response_model=SimulationRunResponse,
    summary="Get simulation run details",
)
def get_run(
    run_id: str,
    db: Session = Depends(get_db),
):
    """Return a single simulation run with metadata."""
    try:
        uid = UUID(run_id)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid run ID: {run_id}")

    run = db.get(SimulationRun, uid)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    run.cell_results = db.scalars(
        select(SimulationCellResult).where(
            SimulationCellResult.run_id == run.id
        )
    ).all()

    return _run_to_response(run)


@router.get(
    "/runs/{run_id}/cells",
    response_model=list[CellResultResponse],
    summary="Get cell-level results for a simulation run",
)
def get_run_cells(
    run_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    readiness: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Return paginated cell-level results for a run."""
    try:
        uid = UUID(run_id)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid run ID: {run_id}")

    run = db.get(SimulationRun, uid)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

    stmt = select(SimulationCellResult).where(
        SimulationCellResult.run_id == uid
    )
    if readiness:
        stmt = stmt.where(SimulationCellResult.readiness_state == readiness)
    stmt = stmt.offset(skip).limit(limit)
    cells = db.scalars(stmt).all()

    return [_cell_result_to_response(c) for c in cells]


# ---------------------------------------------------------------------------
# Simulation history endpoint
# ---------------------------------------------------------------------------


@router.get(
    "/scenarios/{scenario_id}/history",
    response_model=SimulationHistoryResponse,
    summary="Get simulation history summary for a scenario",
)
def get_scenario_history(
    scenario_id: str,
    db: Session = Depends(get_db),
):
    """Return history summary: total runs, last execution, latest readiness."""
    try:
        uid = UUID(scenario_id)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid scenario ID: {scenario_id}")

    scenario = db.get(SimulationScenario, uid)
    if not scenario:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")

    total = db.scalar(
        select(func.count(SimulationRun.id)).where(SimulationRun.scenario_id == uid)
    )

    last_stmt = select(SimulationRun).where(
        SimulationRun.scenario_id == uid
    ).order_by(SimulationRun.executed_at.desc()).limit(1)
    last_run = db.scalars(last_stmt).first()

    return SimulationHistoryResponse(
        scenario_id=str(scenario.id),
        scenario_name=scenario.name,
        total_runs=total if total is not None else 0,
        last_run_executed_at=last_run.executed_at.isoformat() if last_run and last_run.executed_at else None,
        methodology_version="dt-v1.0",
        last_readiness_state=last_run.readiness_state if last_run else "no_baseline",
    )


__all__ = ["router"]