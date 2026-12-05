"""Pydantic schemas for Feature 2 (Personal Environmental Profile).

All fields are optional. Unknown fields are forbidden, enum values are strictly
validated, and explicit ``sensitive_data_consent`` is required before accepting
any sensitive health-related information.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PROFILE_PRIVACY_NOTICE = (
    "Your profile is optional. Basic preferences help tailor general environmental guidance. "
    "Health-related information is optional and sensitive. It is never used to diagnose "
    "conditions or predict illness. You can delete your profile at any time."
)


class AgeGroup(str, Enum):
    UNDER_18 = "under_18"
    AGE_18_TO_34 = "18_to_34"
    AGE_35_TO_54 = "35_to_54"
    AGE_55_TO_64 = "55_to_64"
    AGE_65_PLUS = "65_plus"


class OutdoorActivityLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class OutdoorTimeBand(str, Enum):
    UNDER_1_HOUR = "under_1_hour"
    ONE_TO_THREE_HOURS = "1_to_3_hours"
    OVER_3_HOURS = "over_3_hours"


class TravelMode(str, Enum):
    WALKING = "walking"
    CYCLING = "cycling"
    PUBLIC_TRANSPORT = "public_transport"
    VEHICLE = "vehicle"


def _normalize_optional_str(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _normalize_sensitive_list(values: Optional[List[str]]) -> Optional[List[str]]:
    if values is None:
        return None
    cleaned: List[str] = []
    seen = set()
    for item in values:
        text = str(item).strip()
        if not text:
            continue
        if len(text) > 100:
            raise ValueError("Each sensitive entry must be 100 characters or fewer.")
        key = text.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(text)
    if len(cleaned) > 20:
        raise ValueError("At most 20 items may be stored per sensitive field.")
    return cleaned or None


class _BaseProfilePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nickname: Optional[str] = Field(default=None, max_length=80)
    age: Optional[int] = Field(default=None, ge=0, le=120)
    age_group: Optional[AgeGroup] = None
    outdoor_activity_level: Optional[OutdoorActivityLevel] = None
    outdoor_time_band: Optional[OutdoorTimeBand] = None
    travel_mode: Optional[TravelMode] = None

    # Optional sensitive fields (require explicit sensitive_data_consent=True)
    health_conditions: Optional[List[str]] = None
    environmental_sensitivities: Optional[List[str]] = None
    reported_symptoms: Optional[List[str]] = None
    medications: Optional[List[str]] = None

    @field_validator("nickname", mode="before")
    @classmethod
    def _clean_nickname(cls, value: object) -> Optional[str]:
        if value is None:
            return None
        cleaned = _normalize_optional_str(str(value))
        if cleaned is not None and len(cleaned) > 80:
            raise ValueError("Nickname must be 80 characters or fewer.")
        return cleaned

    @field_validator(
        "health_conditions",
        "environmental_sensitivities",
        "reported_symptoms",
        "medications",
        mode="after",
    )
    @classmethod
    def _clean_sensitive_lists(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        return _normalize_sensitive_list(value)

    def has_any_sensitive_payload(self) -> bool:
        return any(
            bool(getattr(self, field))
            for field in (
                "health_conditions",
                "environmental_sensitivities",
                "reported_symptoms",
                "medications",
            )
        )


class ProfileCreate(_BaseProfilePayload):
    """Create a new optional Personal Environmental Profile."""

    sensitive_data_consent: bool = False

    @model_validator(mode="after")
    def _require_consent_for_sensitive(self) -> "ProfileCreate":
        if self.has_any_sensitive_payload() and not self.sensitive_data_consent:
            raise ValueError(
                "Explicit sensitive_data_consent=True is required before submitting health-related information."
            )
        return self


class ProfileUpdate(_BaseProfilePayload):
    """Update an existing profile; omitted fields are preserved."""

    sensitive_data_consent: Optional[bool] = None

    @model_validator(mode="after")
    def _reject_explicit_false_with_sensitive(self) -> "ProfileUpdate":
        if self.sensitive_data_consent is False and self.has_any_sensitive_payload():
            raise ValueError(
                "Cannot save sensitive health-related fields when sensitive_data_consent is false."
            )
        return self


class ProfileData(BaseModel):
    """Serialized profile returned to the caller (sensitive fields redacted unless requested)."""

    id: UUID
    nickname: Optional[str] = None
    age: Optional[int] = None
    age_group: Optional[AgeGroup] = None
    outdoor_activity_level: Optional[OutdoorActivityLevel] = None
    outdoor_time_band: Optional[OutdoorTimeBand] = None
    travel_mode: Optional[TravelMode] = None
    sensitive_data_consent: bool
    has_sensitive_data: bool
    health_conditions: Optional[List[str]] = None
    environmental_sensitivities: Optional[List[str]] = None
    reported_symptoms: Optional[List[str]] = None
    medications: Optional[List[str]] = None
    privacy_notice: str = PROFILE_PRIVACY_NOTICE
    created_at: datetime
    updated_at: datetime


class ProfileEnvelope(BaseModel):
    """API response envelope for profile endpoints."""

    ok: bool = True
    data: Optional[ProfileData] = None
    message: Optional[str] = None
