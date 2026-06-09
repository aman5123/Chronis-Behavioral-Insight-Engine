from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.anomaly_detector import AnomalyRecord
from src.confidence_scorer import ConfidenceBreakdown, score_confidence
from src.config import ABSTENTION_THRESHOLD, INSIGHT_SLOPE_UNIT_THRESHOLD
from src.pattern_detector import (
    CorrelationResult,
    PatternReport,
    TrendResult,
    WeekOverWeekResult,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Category mapping
# ---------------------------------------------------------------------------

METRIC_CATEGORY: Dict[str, str] = {
    "steps":              "physical_activity",
    "sleep_hours":        "sleep",
    "screen_time_hours":  "screen_time",
    "deep_work_hours":    "productivity",
    "exercise_minutes":   "physical_activity",
}


# ---------------------------------------------------------------------------
# Data structure
# ---------------------------------------------------------------------------

@dataclass
class Insight:
    """A single generated insight for one user/metric combination."""
    user_id: str
    metric: str
    insight_type: str        # "trend", "anomaly", "correlation", "week_over_week"
    insight: str
    confidence: float
    evidence: str
    category: str
    abstained: bool
    abstain_reason: str = ""
    confidence_breakdown: Optional[dict] = field(default=None, repr=False)

    def to_dict(self) -> dict:
        d = {
            "user_id":       self.user_id,
            "metric":        self.metric,
            "insight_type":  self.insight_type,
            "insight":       self.insight,
            "confidence":    round(self.confidence, 4),
            "evidence":      self.evidence,
            "category":      self.category,
            "abstained":     self.abstained,
            "abstain_reason": self.abstain_reason,
        }
        if self.confidence_breakdown:
            d["confidence_breakdown"] = self.confidence_breakdown
        return d


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def generate_insights(
    report: PatternReport,
    anomalies: Optional[List[AnomalyRecord]] = None,
) -> List[Insight]:
    """Generate all insight types from pattern analysis and anomaly detection.

    Insight types produced:
      1. Trend insights (per-metric, from linear regression)
      2. Anomaly insights (per-anomaly, from z-score / Isolation Forest)
      3. Correlation insights (cross-metric)
      4. Week-over-week insights (first half vs second half comparison)
    """
    insights: List[Insight] = []
    n_expected = report.n_days

    # --- 1. Trend insights ---
    for metric, trend in report.trends.items():
        confidence_bd = score_confidence(trend, n_expected_days=n_expected)

        if confidence_bd.should_abstain:
            insight = _make_abstained_insight(
                user_id=report.user_id,
                metric=metric,
                trend=trend,
                confidence_bd=confidence_bd,
            )
        else:
            insight = _make_trend_insight(
                user_id=report.user_id,
                metric=metric,
                trend=trend,
                confidence_bd=confidence_bd,
            )

        insights.append(insight)
        logger.debug(
            "Trend insight for %s/%s: abstained=%s confidence=%.3f",
            report.user_id, metric, insight.abstained, insight.confidence,
        )

    # --- 2. Anomaly insights ---
    if anomalies:
        for anomaly in anomalies:
            insight = _make_anomaly_insight(anomaly)
            insights.append(insight)
            logger.debug(
                "Anomaly insight for %s/%s on %s",
                anomaly.user_id, anomaly.metric, anomaly.date,
            )

    # --- 3. Correlation insights ---
    for corr in report.correlations:
        insight = _make_correlation_insight(report.user_id, corr)
        insights.append(insight)
        logger.debug(
            "Correlation insight for %s: %s ↔ %s (r=%.3f)",
            report.user_id, corr.metric_a, corr.metric_b, corr.pearson_r,
        )

    # --- 4. Week-over-week insights ---
    for metric, wow in report.week_over_week.items():
        if wow.is_significant:
            insight = _make_wow_insight(report.user_id, wow)
            insights.append(insight)
            logger.debug(
                "WoW insight for %s/%s: %s",
                report.user_id, metric, wow.direction,
            )

    return insights


# ---------------------------------------------------------------------------
# Trend insight builders (original, preserved and enhanced)
# ---------------------------------------------------------------------------

def _make_abstained_insight(
    user_id: str,
    metric: str,
    trend: TrendResult,
    confidence_bd: ConfidenceBreakdown,
) -> Insight:
    return Insight(
        user_id=user_id,
        metric=metric,
        insight_type="trend",
        insight="",
        confidence=confidence_bd.final_confidence,
        evidence="",
        category=METRIC_CATEGORY.get(metric, "other"),
        abstained=True,
        abstain_reason=confidence_bd.abstain_reason,
        confidence_breakdown=confidence_bd.to_dict(),
    )


def _make_trend_insight(
    user_id: str,
    metric: str,
    trend: TrendResult,
    confidence_bd: ConfidenceBreakdown,
) -> Insight:
    """Compose a fully evidenced insight for an analysable trend."""

    insight_text = _compose_insight_text(metric, trend)
    evidence_str = _compose_evidence_string(trend)

    return Insight(
        user_id=user_id,
        metric=metric,
        insight_type="trend",
        insight=insight_text,
        confidence=confidence_bd.final_confidence,
        evidence=evidence_str,
        category=METRIC_CATEGORY.get(metric, "other"),
        abstained=False,
        abstain_reason="",
        confidence_breakdown=confidence_bd.to_dict(),
    )


# ---------------------------------------------------------------------------
# Anomaly insight builder (NEW)
# ---------------------------------------------------------------------------

def _make_anomaly_insight(anomaly: AnomalyRecord) -> Insight:
    """Convert a single AnomalyRecord into a human-readable Insight."""
    label = _METRIC_LABELS.get(anomaly.metric, anomaly.metric)

    if anomaly.actual_value > anomaly.expected_value:
        direction = "unusually high"
    else:
        direction = "unusually low"

    insight_text = (
        f"On {anomaly.date}, {label} was {direction} at "
        f"{anomaly.actual_value:.2f} (expected ~{anomaly.expected_value:.2f})."
    )

    # Build evidence from available stats
    evidence_parts = [
        f"actual={anomaly.actual_value:.2f}",
        f"expected={anomaly.expected_value:.2f}",
        f"percentile={anomaly.percentile_rank:.1f}",
    ]
    if anomaly.z_score is not None:
        evidence_parts.append(f"z_score={anomaly.z_score:.3f}")
    if anomaly.anomaly_score is not None:
        evidence_parts.append(f"anomaly_score={anomaly.anomaly_score:.4f}")
    evidence_parts.append(f"method={anomaly.detection_method}")
    evidence_parts.append(f"severity={anomaly.severity}")

    # Confidence for anomalies: based on z-score magnitude or IF score
    if anomaly.z_score is not None:
        # Higher z → higher confidence; normalise to [0.5, 0.95]
        confidence = min(0.95, 0.5 + abs(anomaly.z_score) * 0.1)
    else:
        # IF anomaly score (more negative = more anomalous)
        confidence = min(0.90, 0.5 + abs(anomaly.anomaly_score or 0) * 0.5)

    return Insight(
        user_id=anomaly.user_id,
        metric=anomaly.metric,
        insight_type="anomaly",
        insight=insight_text,
        confidence=round(confidence, 4),
        evidence="; ".join(evidence_parts),
        category=METRIC_CATEGORY.get(anomaly.metric, "other"),
        abstained=False,
        abstain_reason="",
    )


# ---------------------------------------------------------------------------
# Correlation insight builder (NEW)
# ---------------------------------------------------------------------------

def _make_correlation_insight(user_id: str, corr: CorrelationResult) -> Insight:
    """Convert a CorrelationResult into a human-readable Insight."""
    label_a = _METRIC_LABELS.get(corr.metric_a, corr.metric_a)
    label_b = _METRIC_LABELS.get(corr.metric_b, corr.metric_b)

    if corr.direction == "positive":
        rel = "positively correlated with"
    else:
        rel = "negatively correlated with"

    insight_text = (
        f"{label_a.capitalize()} is {corr.strength}ly {rel} {label_b} "
        f"(r = {corr.pearson_r:.3f})."
    )

    evidence = (
        f"pearson_r={corr.pearson_r:.4f}; p={corr.p_value:.6f}; "
        f"n={corr.n_observations}; strength={corr.strength}; "
        f"direction={corr.direction}"
    )

    # Confidence: based on |r| and p-value
    confidence = min(0.95, abs(corr.pearson_r) * 0.8 + (0.15 if corr.p_value < 0.05 else 0.0))

    return Insight(
        user_id=user_id,
        metric=f"{corr.metric_a}↔{corr.metric_b}",
        insight_type="correlation",
        insight=insight_text,
        confidence=round(confidence, 4),
        evidence=evidence,
        category="cross_metric",
        abstained=False,
        abstain_reason="",
    )


# ---------------------------------------------------------------------------
# Week-over-week insight builder (NEW)
# ---------------------------------------------------------------------------

def _make_wow_insight(user_id: str, wow: WeekOverWeekResult) -> Insight:
    """Convert a significant WeekOverWeekResult into a human-readable Insight."""
    label = _METRIC_LABELS.get(wow.metric, wow.metric)

    if wow.direction == "increased":
        verb = "increased"
    elif wow.direction == "decreased":
        verb = "declined"
    else:
        verb = "remained unchanged"

    insight_text = (
        f"{label.capitalize()} {verb} over the past week. "
        f"Average {label} changed from {wow.first_half_mean:.2f} to "
        f"{wow.second_half_mean:.2f} ({wow.percent_change:+.1f}%)."
    )

    evidence = (
        f"first_half_mean={wow.first_half_mean:.2f}; "
        f"second_half_mean={wow.second_half_mean:.2f}; "
        f"change={wow.absolute_change:+.2f}; "
        f"percent_change={wow.percent_change:+.1f}%; "
        f"t={wow.t_statistic:.4f}; p={wow.p_value:.6f}"
    )

    # Confidence: p-value inverted + change magnitude
    raw_conf = (1.0 - wow.p_value) * 0.7 + min(abs(wow.percent_change) / 50, 1.0) * 0.3
    confidence = min(0.95, max(0.40, raw_conf))

    return Insight(
        user_id=user_id,
        metric=wow.metric,
        insight_type="week_over_week",
        insight=insight_text,
        confidence=round(confidence, 4),
        evidence=evidence,
        category=METRIC_CATEGORY.get(wow.metric, "other"),
        abstained=False,
        abstain_reason="",
    )


# ---------------------------------------------------------------------------
# Template helpers
# ---------------------------------------------------------------------------

_METRIC_LABELS = {
    "steps":              "daily step count",
    "sleep_hours":        "sleep duration",
    "screen_time_hours":  "screen time",
    "deep_work_hours":    "deep work hours",
    "exercise_minutes":   "exercise duration",
}

_TREND_VERB = {
    "increasing": "improved",
    "decreasing": "declined",
    "stable":     "remained stable",
}

_TREND_ADV = {
    "increasing": "an upward",
    "decreasing": "a downward",
    "stable":     "no meaningful",
}


def _compose_insight_text(metric: str, trend: TrendResult) -> str:
    """Build a clear, evidence-anchored insight sentence."""
    label      = _METRIC_LABELS.get(metric, metric)
    n          = trend.n_observations
    direction  = trend.trend_label

    # Threshold for "significant" absolute change
    unit_thr = INSIGHT_SLOPE_UNIT_THRESHOLD.get(metric, 0)
    abs_slope = abs(trend.slope_per_day)
    magnitude = "slightly" if abs_slope < unit_thr * 2 else "noticeably"

    if direction == "stable":
        return (
            f"The {label} remained broadly stable over the {n}-day period, "
            f"with no statistically meaningful linear trend detected "
            f"(r = {trend.r_value:.3f}, p = {trend.p_value:.4f})."
        )

    verb = _TREND_VERB[direction]
    adv  = _TREND_ADV[direction]

    # Estimate total change over the window
    total_change = trend.slope_per_day * n
    pct_change   = abs(total_change / trend.mean * 100) if trend.mean else 0

    return (
        f"The {label} showed {adv} trend over the {n}-day observation "
        f"window, {magnitude} {verb} by approximately "
        f"{abs(total_change):.2f} units in total ({pct_change:.1f}% relative "
        f"to the mean of {trend.mean:.2f}). "
        f"The 7-day moving average shifted from {trend.moving_avg_start:.2f} "
        f"to {trend.moving_avg_end:.2f}. "
        f"The user's {label} routine is characterised as a {trend.routine_label}."
    )


def _compose_evidence_string(trend: TrendResult) -> str:
    """Compact evidence string embedded in every non-abstained insight."""
    return (
        f"slope={trend.slope_per_day:+.4f} units/day; "
        f"r={trend.r_value:.3f}; "
        f"p={trend.p_value:.4f}; "
        f"n={trend.n_observations}; "
        f"mean={trend.mean:.2f}; "
        f"std={trend.std:.2f}; "
        f"CV={trend.cv:.3f}; "
        f"MA_start={trend.moving_avg_start:.2f}; "
        f"MA_end={trend.moving_avg_end:.2f}; "
        f"method={trend.detection_method}"
    )