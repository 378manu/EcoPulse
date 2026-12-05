"""OpenAQ air-quality data provider."""
from __future__ import annotations

from typing import Any
import os

from .base import BaseProvider, DataType, ProviderResult, ProviderSpec, IngestionError


class OpenAQProvider(BaseProvider):
    """OpenAQ air-quality provider – requires ``OPENAQ_API_KEY`` env var.

    Endpoint: https://api.openaq.org/v3/measurements
    Parameters: pm25, pm10, no2, so2, co, o3.
    """

    spec = ProviderSpec(
        name="openaq",
        api_url="https://api.openaq.org/v3",
        provider_type="air_quality",
        data_type=DataType.OBSERVED,
        requires_key=True,
        api_key_env_var="OPENAQ_API_KEY",
        notes="OpenAQ v3 API. 401 without key; key must be supplied from environment.",
    )

    async def fetch(self, latitude: float, longitude: float, **kwargs: Any) -> ProviderResult:
        api_key = self.api_key or os.environ.get(self.spec.api_key_env_var)
        if not api_key:
            raise IngestionError("OpenAQ API key not configured", provider=self.spec.name)
        params = {"coordinates": f"{latitude},{longitude}", "radius": 50000, "limit": 100}
        data = await self.get_json(f"{self.spec.api_url}/measurements", params=params)
        return ProviderResult(
            provider=self.spec.name,
            provider_version=data.get("status", ""),
            data_type=DataType.OBSERVED,
            payload=data,
            latitude=latitude,
            longitude=longitude,
        )