"""DataSource model.

Represents an external environmental data provider or API source.
"""

from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModelMixin
from backend.database import Base


class DataSource(Base, BaseModelMixin):
    """Source of environmental observations (API, sensor, citizen-science campaign, etc.)."""

    __tablename__ = "data_source"

    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    provider: Mapped[str] = mapped_column(String(150), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    api_source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    data_licence: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Relationships
    observations: Mapped[list["EnvironmentalObservation"]] = (
        relationship(back_populates="data_source")
    )

    def __repr__(self) -> str:
        return f"<DataSource(name={self.name!r}, provider={self.provider!r})>"
