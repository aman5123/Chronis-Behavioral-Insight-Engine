import numpy as np
import pandas as pd
import pytest

from src.config import METRIC_COLUMNS

@pytest.fixture
def sample_dataframe():
    """A realistic 30-day dataframe for a single user."""
    np.random.seed(42)
    dates = pd.date_range("2026-01-01", periods=30)
    data = {
        "user_id": ["T1"] * 30,
        "date": dates,
        "steps": np.random.normal(8000, 1000, 30),
        "sleep_hours": np.random.normal(7.5, 0.5, 30),
        "screen_time_hours": np.random.normal(4.0, 1.0, 30),
        "deep_work_hours": np.random.normal(3.0, 0.8, 30),
        "exercise_minutes": np.random.normal(45, 15, 30),
    }
    return pd.DataFrame(data)

@pytest.fixture
def single_user_df(sample_dataframe):
    return sample_dataframe

@pytest.fixture
def small_user_df():
    """Dataframe with fewer than MIN_DAYS_FOR_TREND days."""
    dates = pd.date_range("2026-01-01", periods=3)
    data = {
        "user_id": ["T_SMALL"] * 3,
        "date": dates,
        "steps": [5000, 5200, 5100],
        "sleep_hours": [7.0, 7.1, 6.9],
        "screen_time_hours": [3.0, 3.2, 3.1],
        "deep_work_hours": [2.0, 2.1, 2.0],
        "exercise_minutes": [30, 35, 32],
    }
    return pd.DataFrame(data)

@pytest.fixture
def increasing_user_df():
    """Dataframe with a clear increasing trend in steps."""
    dates = pd.date_range("2026-01-01", periods=30)
    steps = np.linspace(5000, 10000, 30) + np.random.normal(0, 100, 30)
    data = {
        "user_id": ["T_INC"] * 30,
        "date": dates,
        "steps": steps,
        "sleep_hours": [7.0] * 30,
        "screen_time_hours": [3.0] * 30,
        "deep_work_hours": [2.0] * 30,
        "exercise_minutes": [30] * 30,
    }
    return pd.DataFrame(data)

@pytest.fixture
def decreasing_user_df():
    """Dataframe with a clear decreasing trend in sleep_hours."""
    dates = pd.date_range("2026-01-01", periods=30)
    sleep = np.linspace(8.0, 5.0, 30) + np.random.normal(0, 0.1, 30)
    data = {
        "user_id": ["T_DEC"] * 30,
        "date": dates,
        "steps": [5000] * 30,
        "sleep_hours": sleep,
        "screen_time_hours": [3.0] * 30,
        "deep_work_hours": [2.0] * 30,
        "exercise_minutes": [30] * 30,
    }
    return pd.DataFrame(data)

@pytest.fixture
def anomalous_user_df():
    """Dataframe with mostly stable data but 2 extreme outliers in steps."""
    dates = pd.date_range("2026-01-01", periods=30)
    steps = np.random.normal(8000, 500, 30)
    steps[10] = 20000  # extreme high
    steps[20] = 1000   # extreme low
    data = {
        "user_id": ["T_ANO"] * 30,
        "date": dates,
        "steps": steps,
        "sleep_hours": [7.5] * 30,
        "screen_time_hours": [4.0] * 30,
        "deep_work_hours": [3.0] * 30,
        "exercise_minutes": [45] * 30,
    }
    return pd.DataFrame(data)
