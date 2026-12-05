"""FastAPI application factory.

Builds the application object used by ``backend.main`` (and by tests).
Root-level routes (``/``, ``/health``, ``/health/database``) are registered
in ``backend.main`` so the existing entry point keeps working unchanged.
"""

from contextlib import asynccontextmanager
import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from .api.routes.v1.router import api_router
from .utils.exceptions import http_exception_handler, unhandled_exception_handler
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def log_gemini_startup_status() -> str:
    """Log whether GEMINI_API_KEY is configured without printing its value."""
    key = (settings.gemini_api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    status_msg = "Gemini key: loaded" if key else "Gemini key: missing"
    logger.info(status_msg)
    logging.getLogger("uvicorn.error").info(status_msg)
    return status_msg


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    log_gemini_startup_status()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="EcoPulse API",
        description="AI-Powered Environmental Health Intelligence",
        version="1.0.0",
        lifespan=_lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    app.add_exception_handler(
        StarletteHTTPException, http_exception_handler
    )
    app.add_exception_handler(Exception, unhandled_exception_handler)

    return app
