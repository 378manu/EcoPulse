"""PersonalExposureProfile model.

Stores a user's personal exposure profile (home, college, workplace, etc.)
linked to a location.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from sqlalchemy import String, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelMixin, TimestampMixin
from backend.database import Base


class ExposureProfileLabel(str, Enum):
    """Profile label for a personal exposure location."""

    HOME = "home"
    WORK = "work"
    COLLEGE = "college"
    GYM = "gym"
    OTHER = "other"


class PersonalExposureProfile(Base, BaseModelMixin, TimestampMixin):
    """A user's personal exposure profile."""

    __tablename__ = "personal_exposure_profile"

    # Foreign keys
    user_profile_id: Mapped[UUID] = mapped_column(
        ForeignKey("user_profile.id", ondelete="RESTRICT"), nullable=False
    )
    location_id: Mapped[UUID] = mapped_column(
        ForeignKey("location.id", ondelete="RESTRICT"), nullable=False
    )

    label: Mapped[ExposureProfileLabel] = mapped_column(
        SQLEnum(ExposureProfileLabel, name="exposure_profile_label"),
        nullable=False,
        default=ExposureProfileLabel.HOME,
    )

    # Relationships
    user_profile: Mapped["UserProfile"] = relationship(
        back_populates="personal_exposure_profiles"
    )
    location: Mapped["Location"] = relationship(back_populates="personal_exposure_profiles")

    def __repr__(self) -> str:
        return f"<PersonalExposureProfile(label={self.label.value})>"
