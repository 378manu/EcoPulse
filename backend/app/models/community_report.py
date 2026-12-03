"""CommunityReport model.

Stores community-submitted reports.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from geoalchemy2 import Geography
from sqlalchemy import String, DateTime, Enum as SQLEnum, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelMixin, TimestampMixin
from backend.database import Base


class ReportCategory(str, Enum):
    """Report category."""

    OBSERVATION = "observation"
    PHOTO = "photo"
    WEATHER_EVENT = "weather_event"
    OTHER = "other"


class VerificationStatus(str, Enum):
    """Verification status."""

    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class ModerationStatus(str, Enum):
    """Moderation status."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class CommunityReport(Base, BaseModelMixin, TimestampMixin):
    """A community-submitted report."""

    __tablename__ = "community_report"

    latitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(nullable=True)

    category: Mapped[ReportCategory] = mapped_column(
        SQLEnum(ReportCategory, name="report_category"), nullable=False
    )
    description: Mapped[str] = mapped_column(nullable=False)
    report_ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # PostGIS geography column (SRID 4326 = WGS84 geographic)
    geom: Mapped[Optional[Geography]] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=True
    )

    evidence_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        SQLEnum(VerificationStatus, name="report_verification_status"),
        nullable=False,
        default=VerificationStatus.PENDING,
    )
    moderation_status: Mapped[ModerationStatus] = mapped_column(
        SQLEnum(ModerationStatus, name="report_moderation_status"),
        nullable=False,
        default=ModerationStatus.PENDING,
    )

    additional_metadata: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_community_report_category", "category"),
        Index("ix_community_report_verification", "verification_status"),
    )

    def __repr__(self) -> str:
        return (
            f"<CommunityReport(category={self.category.value}, "
            f"verification={self.verification_status.value})>"
        )
