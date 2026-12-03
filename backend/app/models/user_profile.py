"""UserProfile model.

Stores a user's profile with email and preferred location.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import String, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID as uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelMixin, TimestampMixin
from backend.database import Base


class UserProfile(Base, BaseModelMixin, TimestampMixin):
    """A user's personal profile linked to their preferred location."""

    __tablename__ = "user_profile"

    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    preferred_location_id: Mapped[uuid | None] = mapped_column(
        ForeignKey("location.id", ondelete="SET NULL"), nullable=True
    )

    # Relationships
    preferred_location: Mapped["Location"] = relationship(
        back_populates="user_profiles"
    )
    personal_exposure_profiles: Mapped[list["PersonalExposureProfile"]] = (
        relationship(back_populates="user_profile")
    )

    def __repr__(self) -> str:
        return f"<UserProfile(display_name={self.display_name!r})>"
