"""AI explanation layer (Gemini REST client + strict numeric/safety validator)."""

from .explainer import (
    REQUIRED_ENDING,
    explain_environmental_risk,
    extract_allowed_numbers,
    validate_explanation,
)

__all__ = [
    "REQUIRED_ENDING",
    "explain_environmental_risk",
    "extract_allowed_numbers",
    "validate_explanation",
]
