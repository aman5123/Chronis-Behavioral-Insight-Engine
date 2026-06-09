from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats

from src.config import (
    METRIC_COLUMNS,
    MIN_DAYS_FOR_TREND,
    MIN_R_FOR_TREND,
    MOVING_AVG_WINDOW,
    ROUTINE_STRONG_CV,
    ROUTINE_WEAK_CV,
    SLOPE_SIGNIFICANCE_RATIO,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class TrendResult:
    """All computed statistics and the human-readable label for one metric."""
    metric: str
    n_observations: int
    mean: float
    std: float
    cv: float                    # coefficient of variation = std / mean
    slope_per_day: float         # units/day from OLS
    r_value: float               # Pearson correlation coefficient
    p_value: float               # two-sided p-value for slope
    trend_label: str             # e.g. "increasing", "stable", "decreasing"
    routine_label: str           # e.g. "strong routine", "weak routine"
    moving_avg_start: float      # mean of first MA window
    moving_avg_end: float        # mean of last MA window
    detection_method: str        # always "linear_regression + moving_average"
    explanation: str             # human-readable sentence

    # Raw arrays kept so the insight layer can re-use them without re-computing
    values: List[float] = field(default_factory=list, repr=False)
    moving_avg: List[float] = field(default_factory=list, repr=False)


@dataclass
class CorrelationResult:
    """Pairwise correlation between two metrics for one user."""
    metric_a: str
    metric_b: str
    pearson_r: float
    p_value: float
    n_observations: int
    strength: str          # "strong", "moderate", "weak"
    direction: str         # "positive", "negative"
    explanation: str

    def to_dict(self) -> dict:
        return {
            "metric_a":       self.metric_a,
            "metric_b":       self.metric_b,
            "pearson_r":      round(self.pearson_r, 4),
            "p_value":        round(self.p_value, 6),
            "n_observations": self.n_observations,
            "strength":       self.strength,
            "direction":      self.direction,
            "explanation":    self.explanation,
        }


@dataclass
class WeekOverWeekResult:
    """Comparison of first half vs second half for one metric."""
    metric: str
    first_half_mean: float
    second_half_mean: float
    absolute_change: float
    percent_change: float        # relative to first half mean
    t_statistic: float
    p_value: float
    is_significant: bool         # p < 0.05 AND meaningful change
    direction: str               # "increased", "decreased", "unchanged"
    explanation: str

    def to_dict(self) -> dict:
        return {
            "metric":           self.metric,
            "first_half_mean":  round(self.first_half_mean, 2),
            "second_half_mean": round(self.second_half_mean, 2),
            "absolute_change":  round(self.absolute_change, 2),
            "percent_change":   round(self.percent_change, 2),
            "t_statistic":      round(self.t_statistic, 4),
            "p_value":          round(self.p_value, 6),
            "is_significant":   self.is_significant,
            "direction":        self.direction,
            "explanation":      self.explanation,
        }


@dataclass
class PatternReport:
    """All trend results for one user."""
    user_id: str
    n_days: int
    trends: Dict[str, TrendResult] = field(default_factory=dict)
    correlations: List[CorrelationResult] = field(default_factory=list)
    week_over_week: Dict[str, WeekOverWeekResult] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def detect_patterns(user_df: pd.DataFrame) -> PatternReport:
    """Run all pattern-detection analyses for a single user.

    Analyses performed:
      1. Per-metric linear trend (regression + rolling mean)
      2. Cross-metric pairwise correlations
      3. Week-over-week (first half vs second half) comparison
    """
    user_id = str(user_df["user_id"].iloc[0])
    n_days  = len(user_df)

    logger.info("Detecting patterns for user %s (%d days)", user_id, n_days)

    report = PatternReport(user_id=user_id, n_days=n_days)

    # --- 1. Per-metric trends ---
    for metric in METRIC_COLUMNS:
        series = user_df[metric].dropna()
        if len(series) < MIN_DAYS_FOR_TREND:
            logger.warning(
                "User %s / %s: only %d observations (min %d). Skipping.",
                user_id, metric, len(series), MIN_DAYS_FOR_TREND,
            )
            continue
        report.trends[metric] = _analyse_metric(metric, series)

    # --- 2. Cross-metric correlations ---
    report.correlations = _compute_correlations(user_df)

    # --- 3. Week-over-week comparison ---
    report.week_over_week = _compute_week_over_week(user_df)

    return report


# ---------------------------------------------------------------------------
# 1. Per-metric trend analysis (original, preserved)
# ---------------------------------------------------------------------------

def _analyse_metric(metric: str, series: pd.Series) -> TrendResult:
    """Run all statistical analyses for one metric series."""
    values    = series.values.astype(float)
    x         = np.arange(len(values), dtype=float)
    n         = len(values)

    mean = float(np.mean(values))
    std  = float(np.std(values, ddof=1))
    cv   = (std / mean) if mean != 0 else 0.0

    slope, intercept, r_value, p_value, std_err = stats.linregress(x, values)
    slope   = float(slope)
    r_value = float(r_value)
    p_value = float(p_value)

    window      = min(MOVING_AVG_WINDOW, n // 2) or 1
    ma          = pd.Series(values).rolling(window, min_periods=1).mean().tolist()
    ma_start    = float(np.mean(ma[:window]))
    ma_end      = float(np.mean(ma[-window:]))

    rel_slope = abs(slope) / mean if mean != 0 else 0.0
    trend_label = _classify_trend(slope, rel_slope, r_value)

    routine_label = _classify_routine(cv)

    explanation = _build_explanation(
        metric, trend_label, routine_label,
        slope, r_value, p_value, mean, std, cv, ma_start, ma_end, n,
    )

    return TrendResult(
        metric=metric,
        n_observations=n,
        mean=mean,
        std=std,
        cv=cv,
        slope_per_day=slope,
        r_value=r_value,
        p_value=p_value,
        trend_label=trend_label,
        routine_label=routine_label,
        moving_avg_start=ma_start,
        moving_avg_end=ma_end,
        detection_method="linear_regression + rolling_mean",
        explanation=explanation,
        values=values.tolist(),
        moving_avg=ma,
    )


def _classify_trend(slope: float, rel_slope: float, r_value: float) -> str:
    """Return a direction label based on slope significance and correlation.

    Conditions:
      - |r| < MIN_R_FOR_TREND          → "stable" (weak linear signal)
      - rel_slope < RATIO threshold    → "stable" (too small to matter)
      - slope > 0                      → "increasing"
      - slope < 0                      → "decreasing"
    """
    if abs(r_value) < MIN_R_FOR_TREND or rel_slope < SLOPE_SIGNIFICANCE_RATIO:
        return "stable"
    return "increasing" if slope > 0 else "decreasing"


def _classify_routine(cv: float) -> str:
    """Classify routine consistency from coefficient of variation."""
    if cv <= ROUTINE_STRONG_CV:
        return "strong routine"
    if cv >= ROUTINE_WEAK_CV:
        return "weak routine"
    return "moderate routine"


def _build_explanation(
    metric: str,
    trend_label: str,
    routine_label: str,
    slope: float,
    r_value: float,
    p_value: float,
    mean: float,
    std: float,
    cv: float,
    ma_start: float,
    ma_end: float,
    n: int,
) -> str:
    """Compose a plain-English paragraph summarising the analysis."""

    labels = {
        "steps":              "daily step count",
        "sleep_hours":        "sleep duration",
        "screen_time_hours":  "screen time",
        "deep_work_hours":    "deep work hours",
        "exercise_minutes":   "exercise duration",
    }
    metric_name = labels.get(metric, metric)

    # Direction sentence
    if trend_label == "stable":
        direction_sentence = (
            f"The {metric_name} remained broadly stable over {n} days "
            f"(slope = {slope:+.4f} units/day, r = {r_value:.3f}), "
            f"indicating no meaningful linear trend."
        )
    else:
        pct_change = abs(slope) * n / mean * 100 if mean else 0
        direction_sentence = (
            f"The {metric_name} showed a {trend_label} trend over {n} days "
            f"(slope = {slope:+.4f} units/day, r = {r_value:.3f}, "
            f"p = {p_value:.4f}), corresponding to approximately "
            f"{pct_change:.1f}% change over the observed period."
        )

    # Moving average context
    ma_sentence = (
        f"The 7-day moving average moved from {ma_start:.2f} at the start "
        f"to {ma_end:.2f} at the end of the period."
    )

    # Routine sentence
    routine_sentence = (
        f"With a coefficient of variation of {cv:.3f}, the data reflects a "
        f"{routine_label} (mean = {mean:.2f}, std = {std:.2f})."
    )

    return " ".join([direction_sentence, ma_sentence, routine_sentence])


# ---------------------------------------------------------------------------
# 2. Cross-metric correlation analysis (NEW)
# ---------------------------------------------------------------------------

_CORRELATION_THRESHOLD_STRONG = 0.5
_CORRELATION_THRESHOLD_MODERATE = 0.3

_METRIC_LABELS = {
    "steps":              "daily step count",
    "sleep_hours":        "sleep duration",
    "screen_time_hours":  "screen time",
    "deep_work_hours":    "deep work hours",
    "exercise_minutes":   "exercise duration",
}


def _compute_correlations(user_df: pd.DataFrame) -> List[CorrelationResult]:
    """Compute pairwise Pearson correlations between all metric columns.

    Only reports pairs with |r| >= moderate threshold (0.3).
    """
    results: List[CorrelationResult] = []

    # Work with non-null rows across all metrics to keep pairs comparable
    available = [m for m in METRIC_COLUMNS if m in user_df.columns]
    if len(available) < 2:
        return results

    for i in range(len(available)):
        for j in range(i + 1, len(available)):
            m_a, m_b = available[i], available[j]
            # Drop rows where either metric is NaN
            pair_df = user_df[[m_a, m_b]].dropna()
            n = len(pair_df)
            if n < MIN_DAYS_FOR_TREND:
                continue

            r, p = stats.pearsonr(pair_df[m_a].values, pair_df[m_b].values)
            r = float(r)
            p = float(p)

            abs_r = abs(r)
            if abs_r < _CORRELATION_THRESHOLD_MODERATE:
                continue  # too weak to report

            if abs_r >= _CORRELATION_THRESHOLD_STRONG:
                strength = "strong"
            else:
                strength = "moderate"

            direction = "positive" if r > 0 else "negative"
            label_a = _METRIC_LABELS.get(m_a, m_a)
            label_b = _METRIC_LABELS.get(m_b, m_b)

            explanation = (
                f"{label_a.capitalize()} and {label_b} show a {strength} "
                f"{direction} correlation (r = {r:.3f}, p = {p:.4f}, "
                f"n = {n}). "
            )
            if direction == "positive":
                explanation += (
                    f"Higher {label_a} tends to coincide with higher {label_b}."
                )
            else:
                explanation += (
                    f"Higher {label_a} tends to coincide with lower {label_b}."
                )

            results.append(CorrelationResult(
                metric_a=m_a,
                metric_b=m_b,
                pearson_r=r,
                p_value=p,
                n_observations=n,
                strength=strength,
                direction=direction,
                explanation=explanation,
            ))

    # Sort by absolute correlation strength, strongest first
    results.sort(key=lambda c: abs(c.pearson_r), reverse=True)
    return results


# ---------------------------------------------------------------------------
# 3. Week-over-week comparison (NEW)
# ---------------------------------------------------------------------------

def _compute_week_over_week(user_df: pd.DataFrame) -> Dict[str, WeekOverWeekResult]:
    """Compare the first half vs second half of the observation window.

    Uses a Welch's t-test to assess whether the difference is statistically
    significant.  A change is labelled "significant" only when p < 0.05 AND
    the absolute percent change exceeds 5%.
    """
    results: Dict[str, WeekOverWeekResult] = {}
    n = len(user_df)
    if n < MIN_DAYS_FOR_TREND:
        return results

    mid = n // 2
    first_half = user_df.iloc[:mid]
    second_half = user_df.iloc[mid:]

    for metric in METRIC_COLUMNS:
        vals_1 = first_half[metric].dropna().values.astype(float)
        vals_2 = second_half[metric].dropna().values.astype(float)

        if len(vals_1) < 3 or len(vals_2) < 3:
            continue

        mean_1 = float(np.mean(vals_1))
        mean_2 = float(np.mean(vals_2))
        abs_change = mean_2 - mean_1
        pct_change = (abs_change / mean_1 * 100) if mean_1 != 0 else 0.0

        # Welch's t-test (unequal variance)
        t_stat, p_val = stats.ttest_ind(vals_1, vals_2, equal_var=False)
        t_stat = float(t_stat)
        p_val = float(p_val)

        is_sig = p_val < 0.05 and abs(pct_change) > 5.0

        if not is_sig:
            direction = "unchanged"
        elif abs_change > 0:
            direction = "increased"
        else:
            direction = "decreased"

        label = _METRIC_LABELS.get(metric, metric)
        if direction == "unchanged":
            explanation = (
                f"{label.capitalize()} showed no significant change between "
                f"the first half (mean = {mean_1:.2f}) and the second half "
                f"(mean = {mean_2:.2f}) of the observation period "
                f"(t = {t_stat:.3f}, p = {p_val:.4f})."
            )
        else:
            explanation = (
                f"{label.capitalize()} {direction} from an average of "
                f"{mean_1:.2f} in the first half to {mean_2:.2f} in the "
                f"second half ({pct_change:+.1f}% change, "
                f"t = {t_stat:.3f}, p = {p_val:.4f})."
            )

        results[metric] = WeekOverWeekResult(
            metric=metric,
            first_half_mean=mean_1,
            second_half_mean=mean_2,
            absolute_change=abs_change,
            percent_change=pct_change,
            t_statistic=t_stat,
            p_value=p_val,
            is_significant=is_sig,
            direction=direction,
            explanation=explanation,
        )

    return results