"""EnvironmentalAlert model.

Represents an alert for an environmental condition at a location.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from sqlalchemy import String, DateTime, Enum as SQLEnum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelMixin, TimestampMixin
from backend.database import Base


class AlertCategory(str, Enum):
    """Alert category."""

    AIR_QUALITY = "air_quality"
    WATER_QUALITY = "water_quality"
    NOISE = "noise"
    HEAT_WAVE = "heat_wave"
    COLD_WAVE = "cold_wave"
    POLLEN = "pollen"
    OTHER = "other"


class Severity(str, Enum):
    """Alert severity level."""

    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(str, Enum):
    """Alert lifecycle status."""

    ACTIVE = "active"
    RESOLVED = "resolved"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class EnvironmentalAlert(Base, BaseModelMixin, TimestampMixin):
    """An environmental alert tied to a location and time window."""

    __tablename__ = "environmental_alert"

    location_id: Mapped[UUID] = mapped_column(
        ForeignKey("location.id", ondelete="RESTRICT"), nullable=False
    )

    category: Mapped[AlertCategory] = mapped_column(
        SQLEnum(AlertCategory, name="alert_category"), nullable=False
    )
    severity: Mapped[Severity] = mapped_column(
        SQLEnum(Severity, name="alert_severity"), nullable=False
    )
    description: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[AlertStatus] = mapped_column(
        SQLEnum(AlertStatus, name="alert_status"),
        nullable=False,
        default=AlertStatus.ACTIVE,
    )
    start_ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    end_ts: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    location: Mapped["Location"] = relationship(back_populates="alerts")

    __table_args__ = (
        Index("ix_alert_location_status", "location_id", "status"),
        Index("ix_alert_category_ts", "category", "start_ts"),
    )

    def __repr__(self) -> str:
        return (
            f"<EnvironmentalAlert("
            f"category={self.category.value}, "
            f"severity={self.severity.value}, "
            f"status={self.status.value})>"
        )
