"""Response envelope helpers."""

from ..schemas.responses import APIResponse


def success(data=None, meta=None) -> APIResponse:
    return APIResponse(ok=True, data=data, meta=meta)


def error(message: str, data=None) -> APIResponse:
    return APIResponse(ok=False, data=data, error=message)
