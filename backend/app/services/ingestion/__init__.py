"""EcoPulse data ingestion package (Open-Meteo weather & CAMS air quality)."""

from .base import (
    BaseProvider,
    DataType,
    IngestionError,
    ProviderResult,
    ProviderSpec,
    http_get_json,
)
from .ingestion_service import DuplicateGuard, IngestionService
from .normalizer import (
    OME_AIR_QUALITY_PARAMETERS,
    OME_OPEN_PARAMETERS,
    records_from_open_meteo_air_quality_payload,
    records_from_open_meteo_current_payload,
    records_from_open_meteo_payload,
    to_measurement_type,
)
from .open_meteo import OpenMeteoAirQualityProvider, OpenMeteoProvider
from .validator import ObservationRecord, normalize_timestamp, validate_coordinates

__all__ = [
    "BaseProvider",
    "DataType",
    "IngestionError",
    "ProviderResult",
    "ProviderSpec",
    "http_get_json",
    "OME_OPEN_PARAMETERS",
    "OME_AIR_QUALITY_PARAMETERS",
    "records_from_open_meteo_payload",
    "records_from_open_meteo_current_payload",
    "records_from_open_meteo_air_quality_payload",
    "to_measurement_type",
    "validate_coordinates",
    "normalize_timestamp",
    "ObservationRecord",
    "IngestionService",
    "DuplicateGuard",
    "OpenMeteoProvider",
    "OpenMeteoAirQualityProvider",
]
