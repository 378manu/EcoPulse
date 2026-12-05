"""Digital Twin simulation ORM models (Phase 6.2).

Stores simulation scenarios, interventions, reproducible run snapshots, and
per-cell comparison results strictly isolated from ``environmental_observation``
and other measured-data tables.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    DateTime,
    Double,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base
from .base import BaseModelMixin, TimestampMixin


class ScenarioStatus(str, Enum):
    """Lifecycle status of a Digital Twin simulation scenario."""

    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class InterventionType(str, Enum):
    """Supported 2D H3 urban intervention types."""

    TREE_CANOPY = "tree_canopy"
    COOL_PAVEMENT = "cool_pavement"
    TRAFFIC_REDUCTION = "traffic_reduction"


class BaselineReadinessState(str, Enum):
    """Baseline data-readiness classification for an H3 cell or simulation run."""

    BASELINE_AVAILABLE = "baseline_available"
    PARTIAL_BASELINE = "partial_baseline"
    NO_BASELINE = "no_baseline"


class SimulationScenario(Base, BaseModelMixin, TimestampMixin):
    """Saved Digital Twin scenario configuration targeting H3 cells."""

    __tablename__ = "simulation_scenario"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[str] = mapped_column(String(150), nullable=False, default="Bengaluru")
    h3_resolution: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    target_h3_cells: Mapped[list] = mapped_column(JSONB, nullable=False)
    status: Mapped[ScenarioStatus] = mapped_column(
        SQLEnum(ScenarioStatus, name="simulation_scenario_status"),
        nullable=False,
        default=ScenarioStatus.DRAFT,
    )
    user_profile_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("user_profile.id", ondelete="SET NULL"),
        nullable=True,
    )

    interventions: Mapped[list["SimulationIntervention"]] = relationship(
        back_populates="scenario",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    runs: Mapped[list["SimulationRun"]] = relationship(
        back_populates="scenario",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    user_profile: Mapped[Optional["UserProfile"]] = relationship()

    __table_args__ = (
        Index("ix_simulation_scenario_city_status", "city", "status"),
        Index("ix_simulation_scenario_user_profile_id", "user_profile_id"),
    )

    def __repr__(self) -> str:
        return f"<SimulationScenario(name={self.name!r}, city={self.city!r}, status={self.status.value})>"


class SimulationIntervention(Base, BaseModelMixin, TimestampMixin):
    """An environmental intervention configured within a simulation scenario."""

    __tablename__ = "simulation_intervention"

    scenario_id: Mapped[UUID] = mapped_column(
        ForeignKey("simulation_scenario.id", ondelete="CASCADE"),
        nullable=False,
    )
    intervention_type: Mapped[InterventionType] = mapped_column(
        SQLEnum(InterventionType, name="simulation_intervention_type"),
        nullable=False,
    )
    intensity_pct: Mapped[float] = mapped_column(Double, nullable=False)
    parameters: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    scenario: Mapped["SimulationScenario"] = relationship(back_populates="interventions")

    __table_args__ = (
        Index("ix_simulation_intervention_scenario_id", "scenario_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<SimulationIntervention("
            f"type={self.intervention_type.value}, "
            f"intensity_pct={self.intensity_pct})>"
        )


class SimulationRun(Base, BaseModelMixin, TimestampMixin):
    """Immutable snapshot of a single Digital Twin simulation execution."""

    __tablename__ = "simulation_run"

    scenario_id: Mapped[UUID] = mapped_column(
        ForeignKey("simulation_scenario.id", ondelete="CASCADE"),
        nullable=False,
    )
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    methodology_version: Mapped[str] = mapped_column(String(32), nullable=False)
    coefficients_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    interventions_snapshot: Mapped[list] = mapped_column(JSONB, nullable=False)
    thresholds_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    h3_resolution: Mapped[int] = mapped_column(Integer, nullable=False)
    target_h3_cells: Mapped[list] = mapped_column(JSONB, nullable=False)
    include_neighbours_k: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    baseline_hours_back: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    baseline_window_start: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    baseline_window_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    air_threshold_set: Mapped[str] = mapped_column(String(20), nullable=False, default="CPCB")
    air_scoring_method: Mapped[str] = mapped_column(String(20), nullable=False, default="linear")
    readiness_state: Mapped[BaselineReadinessState] = mapped_column(
        SQLEnum(BaselineReadinessState, name="baseline_readiness_state"),
        nullable=False,
    )
    summary_metrics: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    scenario: Mapped["SimulationScenario"] = relationship(back_populates="runs")
    cell_results: Mapped[list["SimulationCellResult"]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (
        Index("ix_simulation_run_scenario_id", "scenario_id"),
        Index("ix_simulation_run_executed_at", "executed_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<SimulationRun("
            f"methodology={self.methodology_version!r}, "
            f"readiness={self.readiness_state.value})>"
        )


class SimulationCellResult(Base, BaseModelMixin, TimestampMixin):
    """Per-H3-cell baseline vs simulated result produced by a SimulationRun."""

    __tablename__ = "simulation_cell_result"

    run_id: Mapped[UUID] = mapped_column(
        ForeignKey("simulation_run.id", ondelete="CASCADE"),
        nullable=False,
    )
    h3_index: Mapped[str] = mapped_column(String(32), nullable=False)
    resolution: Mapped[int] = mapped_column(Integer, nullable=False)
    readiness_state: Mapped[BaselineReadinessState] = mapped_column(
        SQLEnum(BaselineReadinessState, name="baseline_readiness_state"),
        nullable=False,
    )
    missing_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    data_classification: Mapped[str] = mapped_column(String(32), nullable=False)
    baseline_parameters: Mapped[dict] = mapped_column(JSONB, nullable=False)
    simulated_parameters: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    baseline_risk: Mapped[dict] = mapped_column(JSONB, nullable=False)
    simulated_risk: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    risk_delta: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    run: Mapped["SimulationRun"] = relationship(back_populates="cell_results")

    __table_args__ = (
        UniqueConstraint("run_id", "h3_index", name="uq_simulation_cell_result_run_h3"),
        Index("ix_simulation_cell_result_run_id", "run_id"),
        Index("ix_simulation_cell_result_h3_index", "h3_index"),
    )

    def __repr__(self) -> str:
        return (
            f"<SimulationCellResult("
            f"h3={self.h3_index!r}, "
            f"readiness={self.readiness_state.value})>"
        )
