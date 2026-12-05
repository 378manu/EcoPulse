"""Backward-compatible alias re-exporting the general engine from ``rules.py``."""

from .rules import (
    PRIORITY_ORDER,
    RECOMMENDATION_CONFIG_PATH,
    evaluate_recommendations,
    load_recommendation_config,
)

__all__ = [
    "PRIORITY_ORDER",
    "RECOMMENDATION_CONFIG_PATH",
    "evaluate_recommendations",
    "load_recommendation_config",
]
