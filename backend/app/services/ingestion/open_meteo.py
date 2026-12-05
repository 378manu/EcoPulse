"""Open-Meteo weather data provider."""
from __future__ import annotations

from typing import Any

from .base import BaseProvider, DataType, ProviderResult, ProviderSpec, IngestionError
from .base import http_get_json


class OpenMeteoProvider(BaseProvider):
    """Open-Meteo weather data provider – no API key required.

    Endpoint: https://api.open-meteo.com/v1/forecast
    Confirmed parameters: temperature_2m, relative_humidity_2m,
    apparent_temperature, wind_speed_10m, wind_direction_10m,
    precipitation, rain, surface_pressure, uv_index, weathercode.
    """

    spec = ProviderSpec(
        name="open-meteo",
        api_url="https://api.open-meteo.com/v1/forecast",
        provider_type="weather",
        data_type=DataType.OBSERVED,
        requires_key=False,
        notes="Parameters confirmed via live API query.",
    )

    async def fetch(self, latitude: float, longitude: float, **kwargs: Any) -> ProviderResult:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current_weather": "true",
            "hourly": "temperature_2m,relative_humidity_2m,"
            "apparent_temperature,"
            "wind_speed_10m,"
            "wind_direction_10m,"
            "precipitation,"
            "rain,"
            "surface_pressure,"
            "uv_index,"
            "weathercode",
        }
        data = await self.get_json(self.spec.api_url, params=params)
        obs_ts = data.get("current_weather", {}).get("time") if data.get("current_weather") else None
        return ProviderResult(
            provider=self.spec.name,
            provider_version=data.get("status", ""),
            data_type=DataType.OBSERVED,
            payload=data,
            latitude=latitude,
            longitude=longitude,
            observation_ts=obs_ts,
        )