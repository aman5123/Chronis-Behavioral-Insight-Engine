from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np
import pandas as pd
from scipy import stats as sp_stats

from src.config import (
    ISO_FOREST_CONTAMINATION,
    ISO_FOREST_MIN_SAMPLES,
    METRIC_COLUMNS,
    ZSCORE_THRESHOLD,
)

logger = logging.getLogger(__name__)

# Lazy import – scikit-learn is optional for minimal environments
try:
    from sklearn.ensemble import IsolationForest
    _SKLEARN_AVAILABLE = True
except ImportError:
    _SKLEARN_AVAILABLE = False
    logger.warning(
        "scikit-learn not found – Isolation Forest detection disabled. "
        "Install with: pip install scikit-learn"
    )


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class AnomalyRecord:
    """Represents a single detected anomaly event."""
    user_id: str
    date: str               # ISO string for JSON serialisation
    metric: str
    actual_value: float
    expected_value: float   # rolling mean excluding this point
    z_score: Optional[float]          # None for Isolation Forest anomalies
    anomaly_score: Optional[float]    # IF decision score (lower = more anomalous)
    detection_method: str   # "z_score" | "isolation_forest"
    severity: str           # "high" | "medium"
    percentile_rank: float  # 0-100, where the value falls in user's history
    explanation: str        # plain English

    def to_dict(self) -> dict:
        return {
            "user_id":         self.user_id,
            "date":            self.date,
            "metric":          self.metric,
            "actual_value":    round(self.actual_value, 4),
            "expected_value":  round(self.expected_value, 4),
            "z_score":         round(self.z_score, 3) if self.z_score is not None else None,
            "anomaly_score":   round(self.anomaly_score, 4) if self.anomaly_score is not None else None,
            "detection_method": self.detection_method,
            "severity":        self.severity,
            "percentile_rank": round(self.percentile_rank, 1),
            "explanation":     self.explanation,
        }


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def detect_anomalies(
    user_df: pd.DataFrame,
    use_isolation_forest: bool = True,
) -> List[AnomalyRecord]:
    """Detect anomalies in a single user's behavioral data.

    Parameters
    ----------
    user_df : pd.DataFrame
        Rows for one user, sorted by date.
    use_isolation_forest : bool
        Whether to also run Isolation Forest.  Defaults to True but is
        silently disabled when scikit-learn is unavailable or when there
        are too few observations.

    Returns
    -------
    List[AnomalyRecord]
        All detected anomalies, sorted by date then metric.
    """
    user_id = str(user_df["user_id"].iloc[0])
    logger.info("Detecting anomalies for user %s (%d rows)", user_id, len(user_df))

    records: List[AnomalyRecord] = []

    #  Method 1: per-metric z-score
    zscore_records = _zscore_anomalies(user_df, user_id)
    records.extend(zscore_records)
    logger.debug("Z-score anomalies for %s: %d", user_id, len(zscore_records))

    # Method 2: multivariate Isolation Forest
    if use_isolation_forest and _SKLEARN_AVAILABLE:
        if len(user_df) >= ISO_FOREST_MIN_SAMPLES:
            if_records = _isolation_forest_anomalies(user_df, user_id, records)
            records.extend(if_records)
            logger.debug("IF anomalies for %s: %d", user_id, len(if_records))
        else:
            logger.info(
                "User %s: only %d rows – Isolation Forest needs %d minimum. Skipped.",
                user_id, len(user_df), ISO_FOREST_MIN_SAMPLES,
            )

    # Sort for deterministic output
    records.sort(key=lambda r: (r.date, r.metric))
    return records


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _compute_percentile(value: float, all_values: np.ndarray) -> float:
    """Return the percentile rank (0-100) of *value* within *all_values*."""
    return float(sp_stats.percentileofscore(all_values, value, kind="rank"))


def _zscore_anomalies(user_df: pd.DataFrame, user_id: str) -> List[AnomalyRecord]:
    """Flag observations whose z-score exceeds ZSCORE_THRESHOLD."""
    records = []

    for metric in METRIC_COLUMNS:
        series = user_df[metric].dropna()
        if len(series) < 3:
            continue

        values = np.asarray(series.values, dtype=float)
        global_mean = np.mean(values)
        global_std  = np.std(values, ddof=1)

        if global_std == 0:
            # No variance – no anomaly possible
            continue

        for idx, (row_idx, row) in enumerate(user_df.iterrows()):
            val = row[metric]
            if pd.isna(val):
                continue

            z = (val - global_mean) / global_std

            if abs(z) < ZSCORE_THRESHOLD:
                continue

            # Expected value: rolling mean of ±7 neighbours, excluding
            # the current point (leave-one-out)
            window_vals = values[max(0, idx - 7) : idx].tolist() + \
                          values[idx + 1 : min(len(values), idx + 8)].tolist()
            expected = float(np.mean(window_vals)) if window_vals else global_mean

            severity = "high" if abs(z) >= ZSCORE_THRESHOLD * 1.5 else "medium"
            direction = "above" if val > expected else "below"
            percentile = _compute_percentile(float(val), values)

            # Contextual explanation
            if percentile >= 95:
                context = f"This is in the top {100 - percentile:.0f}% of recorded days."
            elif percentile <= 5:
                context = f"This is in the bottom {percentile:.0f}% of recorded days."
            else:
                context = f"This sits at the {percentile:.0f}th percentile of recorded days."

            explanation = (
                f"On {row['date'].date()}, {metric} was {val:.2f}, which is "
                f"{abs(z):.2f} standard deviations {direction} the user's mean "
                f"({global_mean:.2f} ± {global_std:.2f}). "
                f"The local expected value was {expected:.2f}. "
                f"{context} "
                f"This was flagged because |z| = {abs(z):.2f} exceeds the "
                f"threshold of {ZSCORE_THRESHOLD}."
            )

            records.append(AnomalyRecord(
                user_id=user_id,
                date=str(row["date"].date()),
                metric=metric,
                actual_value=float(val),
                expected_value=float(round(expected, 4)),
                z_score=round(z, 3),
                anomaly_score=None,
                detection_method="z_score",
                severity=severity,
                percentile_rank=percentile,
                explanation=explanation,
            ))

    return records


def _isolation_forest_anomalies(
    user_df: pd.DataFrame,
    user_id: str,
    existing: List[AnomalyRecord],
) -> List[AnomalyRecord]:
    """Flag multivariate anomalies not already captured by z-score."""
    df_clean = user_df[METRIC_COLUMNS].dropna()
    if len(df_clean) < ISO_FOREST_MIN_SAMPLES:
        return []

    X = df_clean.values

    model = IsolationForest(
        n_estimators=100,
        contamination=ISO_FOREST_CONTAMINATION,
        random_state=42,   # reproducibility
    )
    model.fit(X)

    # decision_function: negative = more anomalous
    scores  = model.decision_function(X)
    labels  = model.predict(X)          # -1 = anomaly, 1 = normal

    # Build a lookup of dates already flagged by z-score to avoid duplicate
    already_flagged = {(r.date, r.metric) for r in existing}

    records = []
    aligned_df = user_df.loc[df_clean.index].reset_index(drop=True)

    for i, (label, score) in enumerate(zip(labels, scores)):
        if label != -1:
            continue

        row    = aligned_df.iloc[i]
        date_s = str(row["date"].date())

        # Build an explanation based on which metrics deviate most from mean
        metric_means = df_clean.mean()
        deviations   = {
            m: abs(row[m] - metric_means[m]) / (df_clean[m].std() + 1e-9)
            for m in METRIC_COLUMNS
        }
        top_metric  = max(deviations.items(), key=lambda item: item[1])[0]
        top_z       = deviations[top_metric]

        if (date_s, top_metric) in already_flagged:
            continue   # already reported

        # Compute percentile for the top contributing metric
        percentile = _compute_percentile(
            float(row[top_metric]),
            df_clean[top_metric].to_numpy(dtype=float),
        )

        explanation = (
            f"Isolation Forest flagged {date_s} as a multivariate anomaly "
            f"(anomaly score = {score:.4f}). "
            f"The largest single-metric deviation on this day was "
            f"{top_metric} = {row[top_metric]:.2f} "
            f"(approx. {top_z:.2f}σ from mean, {percentile:.0f}th percentile). "
            f"Note: Isolation Forest evaluates all metrics jointly, so "
            f"no single metric may be extreme in isolation."
        )

        records.append(AnomalyRecord(
            user_id=user_id,
            date=date_s,
            metric=top_metric,
            actual_value=float(row[top_metric]),
            expected_value=round(float(metric_means[top_metric]), 4),
            z_score=None,
            anomaly_score=round(float(score), 4),
            detection_method="isolation_forest",
            severity="medium",
            percentile_rank=percentile,
            explanation=explanation,
        ))

    return records