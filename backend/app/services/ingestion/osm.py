"""OpenStreetMap / Overpass geographic-context provider.

Used only for context (parks, roads, admin boundaries).  Rate-limit
conscious; small queries only.  May return 502 if the public server is
at capacity – callers should treat that as "unavailable" rather than
failing the request."""
from __future__ import annotations

from typing import Any

import httpx

from .base import BaseProvider, DataType, ProviderResult, ProviderSpec, http_get_json


class OverpassProvider(BaseProvider):
    """OpenStreetMap / Overpass geographic-context provider.

    Used only for context (parks, roads, admin boundaries).  Rate-limit
    conscious; small queries only.
    """

    spec = ProviderSpec(
        name="overpass",
        api_url="https://overpass-api.de/api/interpreter",
        provider_type="geographic_context",
        data_type=DataType.GEO_CONTEXT,
        requires_key=False,
        notes="Small queries only; 502 = server capacity; retry with backoff.",
    )

    async def fetch(self, latitude: float, longitude: float, **kwargs: Any) -> ProviderResult:
        headers = {"User-Agent": "EcoPulse/1.0 (+https://github.com/ecopulse)"}
        # Small query: nearby nodes around the given coordinates
        query = f"[out:json][timeout:10];node(around:500,{latitude},{longitude});out center;"
        async with httpx.AsyncClient(timeout=15.0) as client:
            data = await http_get_json(client, self.spec.api_url, params={"data": query}, headers=headers)
        return ProviderResult(
            provider=self.spec.name,
            provider_version="",
            data_type=DataType.GEO_CONTEXT,
            payload=data,
            latitude=latitude,
            longitude=longitude,
        )