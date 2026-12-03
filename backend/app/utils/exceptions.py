"""Centralised exception handlers returning a consistent error envelope."""

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..schemas.responses import APIResponse

logger = logging.getLogger(__name__)


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Render HTTP exceptions through the standard APIResponse envelope."""

    return JSONResponse(
        status_code=exc.status_code,
        content=APIResponse(ok=False, error=str(exc.detail)).model_dump(),
    )


async def unhandled_exception_handler(request: Request, exc: Exception):
    """Render unexpected errors without leaking internals or secrets."""

    logger.exception("Unhandled request error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content=APIResponse(ok=False, error="Internal server error").model_dump(),
    )
