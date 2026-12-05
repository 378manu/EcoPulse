"""Persistence models for H3 cell risk snapshots, CSI results, and recommendation logs."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from geoalchemy2 import Geography
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base
from .base import BaseModelMixin, TimestampMixin


class CellRiskResult(Base, BaseModelMixin, TimestampMixin):
    """Persisted environmental risk aggregation snapshot for one H3 cell."""

    __tablename__ = "cell_risk_result"

    h3_index: Mapped[str] = mapped_column(String(20), nullable=False)
    resolution: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    centre_lat: Mapped[float] = mapped_column(nullable=False)
    centre_lng: Mapped[float] = mapped_column(nullable=False)
    geom: Mapped[Optional[Geography]] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=True
    )

    air_score: Mapped[Optional[float]] = mapped_column(nullable=True)
    heat_score: Mapped[Optional[float]] = mapped_column(nullable=True)
    readiness_status: Mapped[str] = mapped_column(String(32), nullable=False)
    sources: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    missing_reasons: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    parameters_snapshot: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    csi_results: Mapped[list["CSIResult"]] = relationship(back_populates="cell_risk_result")

    __table_args__ = (
        Index("ix_cell_risk_h3_computed", "h3_index", "computed_at"),
        Index("idx_cell_risk_result_geom", "geom", postgresql_using="gist"),
    )


class CSIResult(Base, BaseModelMixin, TimestampMixin):
    """Persisted Combined Stress Index (CSI) prototype computation."""

    __tablename__ = "csi_result"

    cell_risk_result_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("cell_risk_result.id", ondelete="SET NULL"), nullable=True
    )
    h3_index: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(nullable=True)

    csi_score: Mapped[Optional[float]] = mapped_column(nullable=True)
    air_component: Mapped[Optional[float]] = mapped_column(nullable=True)
    heat_component: Mapped[Optional[float]] = mapped_column(nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    methodology_version: Mapped[str] = mapped_column(String(64), nullable=False)
    disclaimer_label: Mapped[str] = mapped_column(String(255), nullable=False)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    cell_risk_result: Mapped[Optional["CellRiskResult"]] = relationship(
        back_populates="csi_results"
    )

    __table_args__ = (
        Index("ix_csi_result_h3_computed", "h3_index", "computed_at"),
        Index("ix_csi_result_version", "methodology_version"),
    )


class RecommendationLog(Base, BaseModelMixin, TimestampMixin):
    """Optional audit log of deterministic rule-based recommendations."""

    __tablename__ = "recommendation_log"

    latitude: Mapped[float] = mapped_column(nullable=False)
    longitude: Mapped[float] = mapped_column(nullable=False)
    h3_index: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    csi_result_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("csi_result.id", ondelete="SET NULL"), nullable=True
    )
    config_version: Mapped[str] = mapped_column(String(64), nullable=False)
    rules_triggered: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    recommendations: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)

    __table_args__ = (Index("ix_rec_log_h3_created", "h3_index", "created_at"),)
