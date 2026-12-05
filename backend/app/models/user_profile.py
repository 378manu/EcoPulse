"""UserProfile model for Feature 2 (Personal Environmental Profile).

All profile fields are optional. Sensitive health-related columns store
application-level encrypted text and require explicit ``sensitive_data_consent``.
Never used for authentication, medical diagnosis, or disease prediction.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base
from .base import BaseModelMixin, TimestampMixin


class UserProfile(Base, BaseModelMixin, TimestampMixin):
    """Optional user preference and consented sensitive-info profile."""

    __tablename__ = "user_profiles"

    # A. Basic optional preferences
    nickname: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    age_group: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    # B. Outdoor activity & travel preferences
    outdoor_activity_level: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    outdoor_time_band: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    travel_mode: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    # C. Optional sensitive health-related fields (stored encrypted; requires consent)
    health_conditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    environmental_sensitivities: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reported_symptoms: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    medications: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    sensitive_data_consent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    __table_args__ = (
        CheckConstraint("age IS NULL OR (age >= 0 AND age <= 120)", name="ck_user_profiles_age_range"),
    )

    def __repr__(self) -> str:
        # Never expose nickname or sensitive fields in logs/reprs.
        return f"<UserProfile(id={self.id})>"
