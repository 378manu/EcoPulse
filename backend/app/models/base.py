"""Base model mixins shared across all models."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID as pg_uuid
from sqlalchemy.orm import Mapped, declarative_mixin, mapped_column


@declarative_mixin
class TimestampMixin:
    """Adds created_at / updated_at timestamp columns.

    Uses server-side defaults so timestamps are set by the database,
    not the application.  Both columns are timezone-aware (TIMESTAMPTZ).
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


@declarative_mixin
class BaseModelMixin:
    """A common mixin with a UUID primary key.

    Uses a UUID column for distributed / future-proof identifiers.
    The primary key is generated server-side with ``gen_random_uuid()``
    (available through pgcrypto on PostgreSQL 13+).
    """

    id: Mapped[UUID] = mapped_column(
        pg_uuid(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid(),
        nullable=False,
    )
