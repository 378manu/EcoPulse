"""API v1 Personal Environmental Profile routes (Feature 2).

Endpoints:
- POST   /api/v1/profile
- GET    /api/v1/profile/{profile_id}
- PUT    /api/v1/profile/{profile_id}
- DELETE /api/v1/profile/{profile_id}

Limitations of the anonymous-profile model (no user login/accounts):
- Profile records are addressed by a random 128-bit UUIDv4 held in the user's
  browser localStorage. A UUID is an unauthenticated capability identifier, NOT
  strong user authentication.
- Defense-in-depth protections applied here: no listing endpoint exists,
  responses carry ``Cache-Control: no-store``, sensitive fields are encrypted
  at rest and omitted by default unless ``?include_sensitive=true`` is
  explicitly requested for editing, and repeated 404 probes are rate-limited.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.app.schemas.profile import ProfileCreate, ProfileEnvelope, ProfileUpdate
from backend.app.services import profile_service

router = APIRouter(tags=["profile"])


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    response.headers["Pragma"] = "no-cache"


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post(
    "/profile",
    response_model=ProfileEnvelope,
    status_code=201,
    summary="Create an optional Personal Environmental Profile",
)
def create_user_profile(
    body: ProfileCreate,
    response: Response,
    db: Session = Depends(get_db),
):
    """Create an optional profile with a random UUID primary key."""
    _no_store(response)
    profile = profile_service.create_profile(db, body)
    return ProfileEnvelope(
        ok=True,
        data=profile_service.serialize_profile(profile, include_sensitive=False),
        message="Profile saved.",
    )


@router.get(
    "/profile/{profile_id}",
    response_model=ProfileEnvelope,
    summary="Retrieve a Personal Environmental Profile by UUID",
)
def get_user_profile(
    profile_id: UUID,
    request: Request,
    response: Response,
    include_sensitive: bool = Query(
        False,
        description="Set true only when editing sensitive consented fields; redacted by default.",
    ),
    db: Session = Depends(get_db),
):
    """Retrieve a profile by UUID (sensitive fields are redacted unless explicitly requested)."""
    _no_store(response)
    client_ip = _client_key(request)
    profile_service.check_lookup_rate_limit(client_ip)

    profile = profile_service.get_profile(db, profile_id)
    if profile is None:
        profile_service.record_missing_lookup(client_ip)
        raise HTTPException(status_code=404, detail="Profile not found.")

    return ProfileEnvelope(
        ok=True,
        data=profile_service.serialize_profile(profile, include_sensitive=include_sensitive),
    )


@router.put(
    "/profile/{profile_id}",
    response_model=ProfileEnvelope,
    summary="Update a Personal Environmental Profile (preserves omitted optional fields)",
)
def update_user_profile(
    profile_id: UUID,
    body: ProfileUpdate,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Update profile preferences or consented sensitive fields cleanly."""
    _no_store(response)
    client_ip = _client_key(request)
    profile_service.check_lookup_rate_limit(client_ip)

    profile = profile_service.get_profile(db, profile_id)
    if profile is None:
        profile_service.record_missing_lookup(client_ip)
        raise HTTPException(status_code=404, detail="Profile not found.")

    updated = profile_service.update_profile(db, profile, body)
    return ProfileEnvelope(
        ok=True,
        data=profile_service.serialize_profile(updated, include_sensitive=False),
        message="Profile updated.",
    )


@router.delete(
    "/profile/{profile_id}",
    response_model=ProfileEnvelope,
    summary="Delete a Personal Environmental Profile permanently",
)
def delete_user_profile(
    profile_id: UUID,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Permanently delete a profile record from the database."""
    _no_store(response)
    client_ip = _client_key(request)
    profile_service.check_lookup_rate_limit(client_ip)

    profile = profile_service.get_profile(db, profile_id)
    if profile is None:
        profile_service.record_missing_lookup(client_ip)
        raise HTTPException(status_code=404, detail="Profile not found.")

    profile_service.delete_profile(db, profile)
    return ProfileEnvelope(ok=True, data=None, message="Profile deleted permanently.")


__all__ = ["router"]
