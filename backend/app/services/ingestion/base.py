"""Base classes for environmental data providers.

Providers describe where data comes from and implement ``fetch``.
The ingestion service coordinates retrieval, normalization and persistence.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)


class DataType(str, Enum):
    """Semantic kind of a measurement."""

    OBSERVED = "observed"
    MODELLED = "modelled"
    FORECAST = "forecast"
    GEO_CONTEXT = "geographic_context"


class IngestionError(Exception):
    """Raised when a provider request or processing fails."""

    def __init__(self, message: str, *, provider: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.provider = provider
        self.status_code = status_code


@dataclass
class ProviderResult:
    """Raw payload returned by a provider."""

    provider: str
    provider_version: str
    data_type: DataType
    observations: list[dict[str, Any]] = field(default_factory=list)
    geo_context: dict[str, Any] = field(default_factory=dict)
    station: Optional[str] = None
    unit: Optional[str] = None
    observation_ts: Optional[datetime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    retrieved_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source_url: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    payload: dict[str, Any] = field(default_factory=dict)  # raw provider response
    warnings: list[str] = field(default_factory=list)


@dataclass
class ProviderSpec:
    """Immutable description of a provider."""

    name: str
    api_url: str
    provider_type: str
    data_type: str
    requires_key: bool = False
    api_key_env_var: Optional[str] = None
    notes: str = ""
    base_headers: dict[str, str] = field(default_factory=dict)


async def http_get_json(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: Optional[dict] = None,
    headers: Optional[dict] = None,
    timeout: float = 20.0,
) -> dict[str, Any]:
    """GET JSON with 3 retries and exponential backoff.

    Raises IngestionError on unrecoverable failures (HTTP >= 400 except 429
    handling, invalid JSON, timeouts).
    """
    backoff = 1.0
    last_error: Optional[IngestionError] = None
    for attempt in range(4):
        try:
            response = await client.get(url, params=params, headers=headers or {}, timeout=timeout)
            if response.status_code == 429:
                retry_after = float(response.headers.get("Retry-After", backoff * 2))
                logger.warning("Rate limited by %s; sleeping %.1fs", url, retry_after)
                await asyncio.sleep(retry_after)
                continue
            if response.status_code in (401, 403):
                raise IngestionError(
                    "Authentication failed",
                    provider=url,
                    status_code=response.status_code,
                )
            if response.status_code >= 400:
                raise IngestionError(
                    f"HTTP {response.status_code}",
                    provider=url,
                    status_code=response.status_code,
                )
            try:
                return response.json()
            except ValueError as exc:
                raise IngestionError(
                    "Invalid JSON response",
                    provider=url,
                ) from exc
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            last_error = IngestionError(f"Request failed: {exc}")
            logger.warning("Attempt %d/%d failed: %s", attempt + 1, 4, exc)
        except IngestionError:
            raise
        except Exception as exc:  # noqa: BLE001
            last_error = IngestionError(f"Unexpected error: {exc}")
            logger.warning("Attempt %d/%d unexpected: %s", attempt + 1, 4, exc)
        if attempt < 3:
            await asyncio.sleep(backoff)
            backoff *= 2
    raise last_error or IngestionError("Request failed after retries", provider=url)


class BaseProvider:
    """Common HTTP behaviour for providers.

    Subclasses implement ``fetch`` returning a ``ProviderResult``.
    """

    spec: ProviderSpec

    def __init__(self, api_key: Optional[str] = None, timeout: float = 20.0):
        self.api_key = api_key
        self.timeout = timeout

    def _merge_headers(self, headers: Optional[dict] = None) -> dict[str, str]:
        merged = dict(self.spec.base_headers)
        if headers:
            merged.update(headers)
        if self.api_key and self.spec.requires_key:
            merged["X-API-Key"] = self.api_key
        return merged

    async def get_json(
        self,
        url: str,
        *,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> dict:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            return await http_get_json(client, url, params=params, headers=self._merge_headers(headers))