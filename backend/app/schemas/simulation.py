"""Pydantic schemas for Digital Twin simulation API (Phase 6.4)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, field_validator, model_validator

from ..models.simulation import BaselineReadinessState, InterventionType, ScenarioStatus


def _validate_intensity_pct(intensity: Optional[float]) -> Optional[float]:
    """Validate intensity_pct: reject None, bool, NaN, inf; allow 0-100 inclusive."""
    if intensity is None:
        return None
    if isinstance(intensity, bool):
        raise ValueError("Intensity must be a finite number, not a boolean")
    import math
    if not math.isfinite(intensity):
        raise ValueError("Intensity must be a finite number")
    if intensity < 0 or intensity > 100:
        raise ValueError("Intensity must be in range [0, 100]")
    return intensity


def _validate_h3_cell(cell: Optional[str]) -> Optional[str]:
    """Validate H3 cell index using existing geospatial utility."""
    if cell is None:
        return None
    from ..services.geospatial.h3_service import validate_cell
    if not validate_cell(cell):
        raise ValueError(f"Invalid H3 cell index: {cell!r}")
    return cell


# ---------------------------------------------------------------------------
# Intervention schemas
# ---------------------------------------------------------------------------


class InterventionBase(BaseModel):
    """Base intervention schema with common validation."""

    intervention_type: InterventionType
    intensity_pct: Optional[float] = None

    @field_validator("intensity_pct", mode="before")
    @classmethod
    def validate_intensity_pct(cls, v: Optional[float]) -> Optional[float]:
        return _validate_intensity_pct(v)


class InterventionCreate(InterventionBase):
    """Schema for creating a simulation intervention."""

    parameters: Optional[Dict[str, Any]] = None


class InterventionResponse(BaseModel):
    """Schema for an intervention returned by the API."""

    id: str
    scenario_id: str
    intervention_type: InterventionType
    intensity_pct: Optional[float]
    parameters: Optional[Dict[str, Any]]
    created_at: Optional[str]
    updated_at: Optional[str]

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Scenario schemas
# ---------------------------------------------------------------------------


class ScenarioIntervention(BaseModel):
    """Nested schema for interventions within a scenario."""

    intervention_type: InterventionType
    intensity_pct: Optional[float] = None

    @field_validator("intensity_pct", mode="before")
    @classmethod
    def validate_intensity_pct(cls, v: Optional[float]) -> Optional[float]:
        return _validate_intensity_pct(v)


class ScenarioCreate(BaseModel):
    """Schema for creating a new simulation scenario."""

    name: str
    description: Optional[str] = None
    city: Optional[str] = None
    h3_resolution: Optional[int] = None
    target_h3_cells: Optional[List[str]] = None
    interventions: Optional[List[InterventionCreate]] = None

    @model_validator(mode="after")
    def validate_target_cells(self) -> "ScenarioCreate":
        """Validate target H3 cells if provided."""
        if self.target_h3_cells is not None:
            for cell in self.target_h3_cells:
                _validate_h3_cell(cell)
        return self


class ScenarioUpdate(BaseModel):
    """Schema for updating a simulation scenario (partial update)."""

    name: Optional[str] = None
    description: Optional[str] = None
    city: Optional[str] = None
    h3_resolution: Optional[int] = None
    target_h3_cells: Optional[List[str]] = None
    interventions: Optional[List[InterventionCreate]] = None

    @model_validator(mode="after")
    def validate_target_cells(self) -> "ScenarioUpdate":
        """Validate target H3 cells if provided."""
        if self.target_h3_cells is not None:
            for cell in self.target_h3_cells:
                _validate_h3_cell(cell)
        return self


class ScenarioResponse(BaseModel):
    """Schema for a scenario returned by the API."""

    id: str
    name: str
    description: Optional[str]
    city: Optional[str]
    h3_resolution: Optional[int]
    target_h3_cells: Optional[List[str]]
    status: ScenarioStatus
    user_profile_id: Optional[str]
    interventions: List[InterventionResponse]
    created_at: Optional[str]
    updated_at: Optional[str]

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Simulation run schemas
# ---------------------------------------------------------------------------


class SimulationRunCreate(BaseModel):
    """Schema for creating a new simulation run."""

    scenario_id: str
    methodology_version: Optional[str] = None
    baseline_hours_back: Optional[int] = None
    include_neighbours_k: Optional[int] = None
    air_threshold_set: Optional[str] = None
    air_scoring_method: Optional[str] = None

    @model_validator(mode="after")
    def validate_scenario_id(self) -> "SimulationRunCreate":
        """Validate scenario_id is a non-empty string."""
        if not self.scenario_id:
            raise ValueError("scenario_id must be provided")
        return self

    @field_validator("include_neighbours_k", mode="after")
    @classmethod
    def validate_include_neighbours_k(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v < 0:
            raise ValueError("include_neighbours_k must be non-negative")
        return v

    @field_validator("baseline_hours_back", mode="after")
    @classmethod
    def validate_baseline_hours_back(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError("baseline_hours_back must be positive")
        return v


class SimulationRunResponse(BaseModel):
    """Schema for a simulation run returned by the API."""

    id: str
    scenario_id: str
    methodology_version: str
    executed_at: Optional[str]
    readiness_state: BaselineReadinessState
    summary_metrics: Optional[Dict[str, Any]]
    cell_count: Optional[int]
    created_at: Optional[str]
    updated_at: Optional[str]

    model_config = {"from_attributes": True}


class CellResultResponse(BaseModel):
    """Schema for a single H3 cell's simulation result."""

    h3_index: str
    resolution: int
    readiness_state: BaselineReadinessState
    missing_reason: Optional[str]
    data_classification: str
    baseline_parameters: Optional[Dict[str, Any]]
    simulated_parameters: Optional[Dict[str, Any]]
    baseline_risk: Optional[Dict[str, Any]]
    simulated_risk: Optional[Dict[str, Any]]
    risk_delta: Optional[Dict[str, Any]]

    model_config = {"from_attributes": True}


class SimulationRunList(BaseModel):
    """Schema for a paginated list of simulation runs."""

    runs: List[SimulationRunResponse]
    total: int
    limit: int
    offset: int


class SimulationHistoryResponse(BaseModel):
    """Schema for simulation history / overview."""

    scenario_id: str
    scenario_name: str
    total_runs: int
    last_run_executed_at: Optional[str]
    methodology_version: str
    last_readiness_state: BaselineReadinessState

    model_config = {"from_attributes": True}
