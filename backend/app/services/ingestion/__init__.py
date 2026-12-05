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
    records_from_open_meteo_payload,
    records_from_openaq_payload,
)
from .validator import (
    validate_coordinates,
    normalize_timestamp,
    ObservationRecord,
)
from .ingestion_service import IngestionService, DuplicateGuard
from .open_meteo import OpenMeteoProvider
from .openaq import OpenAQProvider
from .osm import OverpassProvider

__all__ = [
    "BaseProvider",
    "DataType",
    "IngestionError",
    "ProviderResult",
    "ProviderSpec",
    "http_get_json",
    "normalize_observation",
    "normalize_observation_with_coords",
    "records_from_open_meteo_payload",
    "records_from_openaq_payload",
    "validate_coordinates",
    "normalize_timestamp",
    "ObservationRecord",
    "IngestionService",
    "DuplicateGuard",
    "OpenMeteoProvider",
    "OpenAQProvider",
    "OverpassProvider",
]