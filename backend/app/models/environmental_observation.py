"""EnvironmentalObservation model.

Stores a single environmental measurement linked to a DataSource and Location.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from sqlalchemy import String, DateTime, Enum as SQLEnum, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelMixin, TimestampMixin
from backend.database import Base


class ObservationQuality(str, Enum):
    """Data quality / validation status."""

    RAW = "raw"
    VALIDATED = "validated"
    REJECTED = "rejected"


class EnvironmentalObservation(Base, BaseModelMixin, TimestampMixin):
    """One environmental measurement."""

    __tablename__ = "environmental_observation"

    data_source_id: Mapped[UUID] = mapped_column(
        ForeignKey("data_source.id", ondelete="RESTRICT"), nullable=False
    )
    location_id: Mapped[UUID] = mapped_column(
        ForeignKey("location.id", ondelete="RESTRICT"), nullable=False
    )

    parameter_name: Mapped[str] = mapped_column(String(50), nullable=False)
    measured_value: Mapped[Optional[float]] = mapped_column(nullable=True)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    original_unit: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    observation_ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    retrieval_ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    collected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    h3_cell: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    measurement_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    quality_status: Mapped[ObservationQuality] = mapped_column(
        SQLEnum(ObservationQuality, name="observation_quality"),
        nullable=False,
        default=ObservationQuality.RAW,
    )

    additional_metadata: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Relationships
    data_source: Mapped["DataSource"] = relationship(back_populates="observations")
    location: Mapped["Location"] = relationship(back_populates="observations")

    __table_args__ = (
        Index("ix_env_obs_location_ts", "location_id", "observation_ts"),
        Index("ix_env_obs_parameter_ts", "parameter_name", "observation_ts"),
        Index("ix_env_obs_collected_at", "collected_at"),
        Index("ix_env_obs_h3_cell", "h3_cell"),
        UniqueConstraint(
            "location_id",
            "parameter_name",
            "collected_at",
            name="uq_env_obs_location_param_collected",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<EnvironmentalObservation("
            f"param={self.parameter_name!r}, "
            f"value={self.measured_value}, "
            f"ts={self.observation_ts.isoformat()})>"
        )
