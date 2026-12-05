"""Service layer for Feature 2 (Personal Environmental Profile).

Handles:
- Application-level Fernet encryption of sensitive health-related columns.
- Consent verification and automatic purging when consent is withdrawn.
- Partial updates that preserve omitted optional fields.
- Redacted serialization by default so sensitive fields are not exposed unnecessarily.
- Anti-enumeration rate limiting on repeated missing-UUID lookups.
- Zero logging of sensitive personal data.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import time
from collections import defaultdict, deque
from typing import Deque, Dict, List, Optional
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.config import settings
from backend.app.models.user_profile import UserProfile
from backend.app.schemas.profile import (
    PROFILE_PRIVACY_NOTICE,
    ProfileCreate,
    ProfileData,
    ProfileUpdate,
)

logger = logging.getLogger(__name__)

_ENC_PREFIX = "enc:v1:"
_SENSITIVE_COLUMNS = (
    "health_conditions",
    "environmental_sensitivities",
    "reported_symptoms",
    "medications",
)

# Simple sliding-window tracker for missing-profile probes (anonymous-UUID defense-in-depth).
_NOT_FOUND_WINDOW_SECONDS = 60.0
_NOT_FOUND_MAX_ATTEMPTS = 30
_missing_lookups_by_client: Dict[str, Deque[float]] = defaultdict(deque)


def _get_fernet() -> Fernet:
    raw_key = (settings.profile_encryption_key or "").strip()
    if raw_key:
        try:
            return Fernet(raw_key.encode("utf-8"))
        except Exception:
            digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
            return Fernet(base64.urlsafe_b64encode(digest))

    if settings.environment.lower() == "production":
        raise RuntimeError(
            "PROFILE_ENCRYPTION_KEY must be configured in production for sensitive profile encryption."
        )

    # Local dev / test fallback derived deterministically so encrypted columns remain readable across restarts.
    seed = f"ecopulse-local-profile-key:{settings.database_url}".encode("utf-8")
    digest = hashlib.sha256(seed).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_sensitive_values(values: Optional[List[str]]) -> Optional[str]:
    """Encrypt a list of sensitive strings with Fernet before persisting."""
    if not values:
        return None
    payload = json.dumps(values, ensure_ascii=False).encode("utf-8")
    token = _get_fernet().encrypt(payload).decode("ascii")
    return f"{_ENC_PREFIX}{token}"


def decrypt_sensitive_values(ciphertext: Optional[str]) -> Optional[List[str]]:
    """Decrypt a stored Fernet token back into a list of strings."""
    if not ciphertext:
        return None
    token_str = ciphertext
    if token_str.startswith(_ENC_PREFIX):
        token_str = token_str[len(_ENC_PREFIX) :]
    try:
        raw = _get_fernet().decrypt(token_str.encode("ascii"))
        parsed = json.loads(raw.decode("utf-8"))
        if isinstance(parsed, list):
            return [str(x) for x in parsed if str(x).strip()]
    except (InvalidToken, ValueError, TypeError):
        logger.warning("Failed to decrypt sensitive profile field cleanly.")
    return None


def check_lookup_rate_limit(client_key: str) -> None:
    """Block excessive consecutive 404 probes against anonymous profile UUIDs."""
    now = time.monotonic()
    q = _missing_lookups_by_client[client_key]
    while q and now - q[0] > _NOT_FOUND_WINDOW_SECONDS:
        q.popleft()
    if len(q) >= _NOT_FOUND_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Too many failed profile lookup attempts. Please try again shortly.",
        )


def record_missing_lookup(client_key: str) -> None:
    now = time.monotonic()
    q = _missing_lookups_by_client[client_key]
    while q and now - q[0] > _NOT_FOUND_WINDOW_SECONDS:
        q.popleft()
    q.append(now)


def serialize_profile(profile: UserProfile, *, include_sensitive: bool = False) -> ProfileData:
    """Convert ORM UserProfile to ProfileData, redacting sensitive fields by default."""
    has_sensitive = any(bool(getattr(profile, col)) for col in _SENSITIVE_COLUMNS)

    health_conditions = None
    environmental_sensitivities = None
    reported_symptoms = None
    medications = None

    if include_sensitive and profile.sensitive_data_consent:
        health_conditions = decrypt_sensitive_values(profile.health_conditions)
        environmental_sensitivities = decrypt_sensitive_values(profile.environmental_sensitivities)
        reported_symptoms = decrypt_sensitive_values(profile.reported_symptoms)
        medications = decrypt_sensitive_values(profile.medications)

    return ProfileData(
        id=profile.id,
        nickname=profile.nickname,
        age=profile.age,
        age_group=profile.age_group,
        outdoor_activity_level=profile.outdoor_activity_level,
        outdoor_time_band=profile.outdoor_time_band,
        travel_mode=profile.travel_mode,
        sensitive_data_consent=bool(profile.sensitive_data_consent),
        has_sensitive_data=has_sensitive,
        health_conditions=health_conditions,
        environmental_sensitivities=environmental_sensitivities,
        reported_symptoms=reported_symptoms,
        medications=medications,
        privacy_notice=PROFILE_PRIVACY_NOTICE,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def create_profile(db: Session, payload: ProfileCreate) -> UserProfile:
    """Create a new anonymous optional profile in PostgreSQL."""
    consent = bool(payload.sensitive_data_consent)
    profile = UserProfile(
        nickname=payload.nickname,
        age=payload.age,
        age_group=payload.age_group.value if payload.age_group else None,
        outdoor_activity_level=(
            payload.outdoor_activity_level.value if payload.outdoor_activity_level else None
        ),
        outdoor_time_band=payload.outdoor_time_band.value if payload.outdoor_time_band else None,
        travel_mode=payload.travel_mode.value if payload.travel_mode else None,
        health_conditions=encrypt_sensitive_values(payload.health_conditions) if consent else None,
        environmental_sensitivities=(
            encrypt_sensitive_values(payload.environmental_sensitivities) if consent else None
        ),
        reported_symptoms=encrypt_sensitive_values(payload.reported_symptoms) if consent else None,
        medications=encrypt_sensitive_values(payload.medications) if consent else None,
        sensitive_data_consent=consent,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    logger.info("Created optional profile id=%s", profile.id)
    return profile


def get_profile(db: Session, profile_id: UUID) -> Optional[UserProfile]:
    """Fetch profile by UUID or return None."""
    return db.get(UserProfile, profile_id)


def update_profile(
    db: Session,
    profile: UserProfile,
    payload: ProfileUpdate,
) -> UserProfile:
    """Update profile while preserving omitted optional fields and enforcing consent."""
    data = payload.model_dump(exclude_unset=True)

    new_consent = (
        bool(data["sensitive_data_consent"])
        if "sensitive_data_consent" in data and data["sensitive_data_consent"] is not None
        else bool(profile.sensitive_data_consent)
    )

    if any(col in data and data[col] for col in _SENSITIVE_COLUMNS) and not new_consent:
        raise HTTPException(
            status_code=422,
            detail="Explicit sensitive_data_consent=True is required before storing health-related information.",
        )

    for scalar_field in (
        "nickname",
        "age",
        "age_group",
        "outdoor_activity_level",
        "outdoor_time_band",
        "travel_mode",
    ):
        if scalar_field in data:
            val = data[scalar_field]
            if hasattr(val, "value"):
                val = val.value
            setattr(profile, scalar_field, val)

    profile.sensitive_data_consent = new_consent

    if not new_consent:
        # Withdrawing consent purges all previously stored sensitive values immediately.
        for col in _SENSITIVE_COLUMNS:
            setattr(profile, col, None)
    else:
        for col in _SENSITIVE_COLUMNS:
            if col in data:
                setattr(profile, col, encrypt_sensitive_values(data[col]))

    db.add(profile)
    db.commit()
    db.refresh(profile)
    logger.info("Updated optional profile id=%s", profile.id)
    return profile


def delete_profile(db: Session, profile: UserProfile) -> None:
    """Permanently delete a profile record."""
    profile_id = profile.id
    db.delete(profile)
    db.commit()
    logger.info("Deleted optional profile id=%s", profile_id)
