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
        data_type=DataType.MODELLED,
        requires_key=False,
        notes="Open-Meteo NWP weather model (current & hourly); not a direct ground station sensor.",
    )

    async def fetch(self, latitude: float, longitude: float, **kwargs: Any) -> ProviderResult:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "timezone": "UTC",
            "current_weather": "true",
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "precipitation,rain,wind_speed_10m,wind_direction_10m,"
                "surface_pressure,uv_index"
            ),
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
        obs_ts = (
            (data.get("current") or {}).get("time")
            or (data.get("current_weather") or {}).get("time")
        )
        return ProviderResult(
            provider=self.spec.name,
            provider_version=str(data.get("generationtime_ms", "")),
            data_type=DataType.MODELLED,
            payload=data,
            latitude=latitude,
            longitude=longitude,
            observation_ts=obs_ts,
            source_url=self.spec.api_url,
        )


class OpenMeteoAirQualityProvider(BaseProvider):
    """Open-Meteo CAMS-based air quality provider – no API key required.

    Endpoint: https://air-quality-api.open-meteo.com/v1/air-quality
    Model-based air quality estimates (NOT official ground sensor measurements).
    """

    spec = ProviderSpec(
        name="open-meteo-air-quality",
        api_url="https://air-quality-api.open-meteo.com/v1/air-quality",
        provider_type="air_quality",
        data_type=DataType.MODELLED,
        requires_key=False,
        notes="Open-Meteo CAMS model-based air quality; not official sensor measurements.",
    )

    async def fetch(self, latitude: float, longitude: float, **kwargs: Any) -> ProviderResult:
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "timezone": "UTC",
            "current": "pm2_5,pm10,nitrogen_dioxide,carbon_monoxide,ozone,sulphur_dioxide",
            "hourly": "pm2_5,pm10,nitrogen_dioxide,carbon_monoxide,ozone,sulphur_dioxide",
        }
        data = await self.get_json(self.spec.api_url, params=params)
        obs_ts = (data.get("current") or {}).get("time")
        return ProviderResult(
            provider=self.spec.name,
            provider_version=str(data.get("generationtime_ms", "")),
            data_type=DataType.MODELLED,
            payload=data,
            latitude=latitude,
            longitude=longitude,
            observation_ts=obs_ts,
            source_url=self.spec.api_url,
        )