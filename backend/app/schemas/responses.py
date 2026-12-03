"""Pydantic response schemas used across the API."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """Consistent envelope for every API response."""

    ok: bool
    data: T | None = None
    error: str | None = None
    meta: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    """Health status payload."""

    status: str
    database: str | None = None
