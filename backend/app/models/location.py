"""Location model.

Represents a named geographic location with PostGIS geography column.
"""

from typing import Optional

from geoalchemy2 import Geography
from sqlalchemy import String, func
from sqlalchemy.dialects.postgresql import UUID as uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelMixin, TimestampMixin
from backend.database import Base


class Location(Base, BaseModelMixin, TimestampMixin):
    """A named place with coordinates and PostGIS geography."""

    __tablename__ = "location"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(nullable=True)
    location_type: Mapped[str] = mapped_column(String(50), nullable=False)
    city: Mapped[str | None] = mapped_column(String(150), nullable=True)
    region: Mapped[str | None] = mapped_column(String(150), nullable=True)

    # PostGIS geography column (SRID 4326 = WGS84 geographic)
    geom: Mapped[Geography] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=True
    )

    # Relationships
    observations: Mapped[list["EnvironmentalObservation"]] = (
        relationship(back_populates="location")
    )
    alerts: Mapped[list["EnvironmentalAlert"]] = relationship(
        back_populates="location"
    )
    user_profiles: Mapped[list["UserProfile"]] = relationship(
        back_populates="preferred_location"
    )
    personal_exposure_profiles: Mapped[list["PersonalExposureProfile"]] = (
        relationship(back_populates="location")
    )

    def __repr__(self) -> str:
        return f"<Location(name={self.name!r})>"

    @property
    def coordinates(self) -> tuple[Optional[float], Optional[float]]:
        return (self.latitude, self.longitude)

    @coordinates.setter
    def coordinates(self, value: tuple[float, float]) -> None:
        lat, lon = value
        self.latitude = lat
        self.longitude = lon
        self.geom = f"SRID=4326;POINT({lon} {lat})"
