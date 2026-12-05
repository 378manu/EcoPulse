"""General Recommendation Engine (Feature 7)."""

from .rules import (
    RECOMMENDATION_CONFIG_PATH,
    evaluate_recommendations,
    load_recommendation_config,
)

__all__ = [
    "RECOMMENDATION_CONFIG_PATH",
    "evaluate_recommendations",
    "load_recommendation_config",
]
