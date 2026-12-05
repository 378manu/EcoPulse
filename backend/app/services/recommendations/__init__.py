"""Deterministic rule-based Smart Recommendation Engine."""

from .engine import (
    RECOMMENDATION_CONFIG_PATH,
    evaluate_recommendations,
    load_recommendation_config,
)

__all__ = [
    "RECOMMENDATION_CONFIG_PATH",
    "evaluate_recommendations",
    "load_recommendation_config",
]
