from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import pandas as pd

from src.config import REQUIRED_COLUMNS, METRIC_COLUMNS

logger = logging.getLogger(__name__)


class DataValidationError(ValueError):
    pass


def load_data(filepath: str | Path) -> pd.DataFrame:

    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Data file not found: {filepath}")

    logger.info("Loading data from %s", filepath)
    df = pd.read_csv(filepath)

    df = _validate_schema(df)
    df = _coerce_types(df)
    df = _check_data_quality(df)

    # Sort once so every downstream consumer gets chronological order
    df = df.sort_values(["user_id", "date"]).reset_index(drop=True)

    logger.info(
        "Data loaded: %d rows, %d users, date range %s – %s",
        len(df),
        df["user_id"].nunique(),
        df["date"].min().date(),
        df["date"].max().date(),
    )
    return df


def _validate_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Check that all required columns are present."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataValidationError(
            f"Missing required columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )
    # Keep only recognised columns (defensive: drop extras silently)
    return df[REQUIRED_COLUMNS].copy()


def _coerce_types(df: pd.DataFrame) -> pd.DataFrame:
    try:
        df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
    except Exception as exc:
        raise DataValidationError(
            "Column 'date' could not be parsed as YYYY-MM-DD dates. "
            f"Original error: {exc}"
        ) from exc

    for col in METRIC_COLUMNS:
        if not pd.api.types.is_numeric_dtype(df[col]):
            df[col] = pd.to_numeric(df[col], errors="coerce")
            n_bad = df[col].isna().sum()
            if n_bad > 0:
                logger.warning(
                    "Column '%s': %d value(s) could not be parsed as numbers "
                    "and were set to NaN.",
                    col,
                    n_bad,
                )

    df["user_id"] = df["user_id"].astype(str).str.strip()
    return df


def _check_data_quality(df: pd.DataFrame) -> pd.DataFrame:
    """Log data quality issues; do not silently fill gaps."""
    total_nulls = df[METRIC_COLUMNS].isna().sum().sum()
    if total_nulls > 0:
        logger.warning(
            "%d NaN value(s) found in metric columns after type coercion. "
            "These rows will be excluded from per-metric analysis.",
            total_nulls,
        )

    dupes = df.duplicated(subset=["user_id", "date"]).sum()
    if dupes > 0:
        logger.warning(
            "%d duplicate (user_id, date) rows found. "
            "Keeping first occurrence.",
            dupes,
        )
        df = df.drop_duplicates(subset=["user_id", "date"], keep="first")

    return df


def get_user_data(df: pd.DataFrame, user_id: str) -> pd.DataFrame:

    user_df = df[df["user_id"] == user_id].copy()
    if user_df.empty:
        raise KeyError(f"User '{user_id}' not found in dataset.")
    return user_df.sort_values("date").reset_index(drop=True)