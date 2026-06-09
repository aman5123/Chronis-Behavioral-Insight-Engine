from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Dict

from src.config import (
    ABSTENTION_THRESHOLD,
    CONFIDENCE_WEIGHTS,
    MIN_DAYS_FOR_TREND,
)
from src.pattern_detector import TrendResult

logger = logging.getLogger(__name__)


# Data structure

@dataclass
class ConfidenceBreakdown:
    """Detailed confidence report for one metric trend."""
    metric: str
    final_confidence: float

    # Sub-scores (each in [0, 1])
    trend_strength_score:     float
    data_completeness_score:  float
    consistency_score:        float
    sample_size_score:        float

    # Weights used (mirrored from config for transparency)
    weights: Dict[str, float]

    # Whether to abstain
    should_abstain: bool
    abstain_reason: str = ""

    def to_dict(self) -> dict:
        return {
            "metric":            self.metric,
            "final_confidence":  round(self.final_confidence, 4),
            "sub_scores": {
                "trend_strength":    round(self.trend_strength_score, 4),
                "data_completeness": round(self.data_completeness_score, 4),
                "consistency":       round(self.consistency_score, 4),
                "sample_size":       round(self.sample_size_score, 4),
            },
            "weights":           self.weights,
            "should_abstain":    self.should_abstain,
            "abstain_reason":    self.abstain_reason,
        }


# Public interface

def score_confidence(
    trend: TrendResult,
    n_expected_days: int,
) -> ConfidenceBreakdown:

    #  Sub-score 1: trend strength 
    # |r| directly maps to [0, 1].  A perfect linear relationship gives 1.0.
    trend_strength_score = min(1.0, abs(trend.r_value))

    #  Sub-score 2: data completeness ─
    # Fraction of expected days that have observations.
    completeness = trend.n_observations / max(n_expected_days, 1)
    data_completeness_score = min(1.0, completeness)

    #  Sub-score 3: consistency (inverse normalised CV) ─
    # CV = std/mean.  Low CV → stable behaviour → high confidence.
    # We normalise: score = max(0, 1 - CV).
    # CV > 1 → score clamped to 0 (extreme noise).
    consistency_score = max(0.0, 1.0 - trend.cv)

    #  Sub-score 4: sample size ─
    # Use log scale so there are diminishing returns past ~30 days.
    # log(n) / log(max_expected)  normalised to [0, 1].
    # Minimum meaningful samples = MIN_DAYS_FOR_TREND.
    if trend.n_observations < MIN_DAYS_FOR_TREND:
        sample_size_score = 0.0
    else:
        log_n       = math.log(trend.n_observations)
        log_max     = math.log(max(n_expected_days, trend.n_observations))
        sample_size_score = min(1.0, log_n / log_max if log_max > 0 else 1.0)

    #  Weighted aggregate ─
    w = CONFIDENCE_WEIGHTS
    final_confidence = (
        w["trend_strength"]    * trend_strength_score
        + w["data_completeness"] * data_completeness_score
        + w["consistency"]       * consistency_score
        + w["sample_size"]       * sample_size_score
    )
    final_confidence = max(0.0, min(1.0, final_confidence))

    #  Abstention decision 
    should_abstain, reason = _evaluate_abstention(
        final_confidence,
        trend,
        data_completeness_score,
        sample_size_score,
    )

    breakdown = ConfidenceBreakdown(
        metric=trend.metric,
        final_confidence=round(final_confidence, 4),
        trend_strength_score=round(trend_strength_score, 4),
        data_completeness_score=round(data_completeness_score, 4),
        consistency_score=round(consistency_score, 4),
        sample_size_score=round(sample_size_score, 4),
        weights=dict(w),
        should_abstain=should_abstain,
        abstain_reason=reason,
    )

    logger.debug(
        "Confidence for %s/%s: %.3f (abstain=%s)",
        "?", trend.metric, final_confidence, should_abstain,
    )
    return breakdown


def _evaluate_abstention(
    confidence: float,
    trend: TrendResult,
    completeness: float,
    sample_score: float,
) -> tuple[bool, str]:
    """Decide whether to abstain and compose a reason string.

    We abstain for three independent reasons:
      A) confidence too low overall
      B) too few data points regardless of score
      C) trend is statistically non-significant (p > 0.05 AND r too low)
    """
    reasons = []

    if trend.n_observations < MIN_DAYS_FOR_TREND:
        reasons.append(
            f"insufficient data: {trend.n_observations} observations "
            f"(minimum {MIN_DAYS_FOR_TREND} required)"
        )

    if completeness < 0.5:
        reasons.append(
            f"data completeness too low ({completeness:.0%} of expected days present)"
        )

    if confidence < ABSTENTION_THRESHOLD:
        reasons.append(
            f"overall confidence {confidence:.3f} is below "
            f"abstention threshold {ABSTENTION_THRESHOLD}"
        )

    # Even if confidence is borderline, abstain for truly flat trends
    if (trend.trend_label == "stable"
            and abs(trend.r_value) < 0.15
            and trend.p_value > 0.10):
        reasons.append(
            f"no meaningful trend detected "
            f"(r={trend.r_value:.3f}, p={trend.p_value:.3f})"
        )

    if reasons:
        return True, "; ".join(reasons)
    return False, ""