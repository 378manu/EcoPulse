"""EcoPulse data ingestion package.

Exposes:
- Provider connectors: OpenMeteoProvider, OpenAQProvider, OverpassProvider
- Core types: ProviderSpec, ProviderResult, DataType, IngestionError
- Normalizer and validator utilities
- IngestionService for orchestration
- DuplicateGuard for dedup tracking
"""

from .base import (
    BaseProvider,
    DataType,
    IngestionError,
    ProviderResult,
    ProviderSpec,
    http_get_json,
)
from .normalizer import (
    OME_AIR_QUALITY_PARAMETERS,
    OME_OPEN_PARAMETERS,
    OPENAQ_PARAMETERS,
    records_from_open_meteo_air_quality_payload,
    records_from_open_meteo_current_payload,
    records_from_open_meteo_payload,
    records_from_openaq_payload,
    to_measurement_type,
)
from .validator import (
    validate_coordinates,
    normalize_timestamp,
    ObservationRecord,
)
from .ingestion_service import IngestionService, DuplicateGuard
from .open_meteo import OpenMeteoAirQualityProvider, OpenMeteoProvider
from .openaq import OpenAQProvider
from .osm import OverpassProvider

__all__ = [
    "BaseProvider",
    "DataType",
    "IngestionError",
    "ProviderResult",
    "ProviderSpec",
    "http_get_json",
    "OME_OPEN_PARAMETERS",
    "OME_AIR_QUALITY_PARAMETERS",
    "OPENAQ_PARAMETERS",
    "records_from_open_meteo_payload",
    "records_from_open_meteo_current_payload",
    "records_from_open_meteo_air_quality_payload",
    "records_from_openaq_payload",
    "to_measurement_type",
    "validate_coordinates",
    "normalize_timestamp",
    "ObservationRecord",
    "IngestionService",
    "DuplicateGuard",
    "OpenMeteoProvider",
    "OpenMeteoAirQualityProvider",
    "OpenAQProvider",
    "OverpassProvider",
]