import pandas as pd
import pytest
from pathlib import Path

from src.data_loader import load_data, get_user_data, DataValidationError
from src.config import DEFAULT_DATA_FILE

def test_load_data_valid_file():
    df = load_data(DEFAULT_DATA_FILE)
    assert not df.empty
    assert "user_id" in df.columns
    assert "date" in df.columns

def test_load_data_file_not_found():
    with pytest.raises(FileNotFoundError):
        load_data("non_existent_file.csv")

def test_validate_schema_missing_columns(tmp_path):
    df = pd.DataFrame({"user_id": ["U1"], "date": ["2026-01-01"]})
    file_path = tmp_path / "bad_data.csv"
    df.to_csv(file_path, index=False)
    with pytest.raises(DataValidationError):
        load_data(file_path)

def test_coerce_types_date_parsing(tmp_path):
    df = pd.DataFrame({
        "user_id": ["U1"], 
        "date": ["not a date"],
        "steps": [5000],
        "sleep_hours": [7.0],
        "screen_time_hours": [3.0],
        "deep_work_hours": [2.0],
        "exercise_minutes": [30]
    })
    file_path = tmp_path / "bad_date.csv"
    df.to_csv(file_path, index=False)
    with pytest.raises(DataValidationError):
        load_data(file_path)

def test_get_user_data_valid(sample_dataframe):
    user_df = get_user_data(sample_dataframe, "T1")
    assert not user_df.empty
    assert all(user_df["user_id"] == "T1")

def test_get_user_data_invalid(sample_dataframe):
    with pytest.raises(KeyError):
        get_user_data(sample_dataframe, "INVALID_USER")

def test_duplicate_handling(tmp_path):
    # Create duplicate rows
    df = pd.DataFrame({
        "user_id": ["U1", "U1"], 
        "date": ["2026-01-01", "2026-01-01"],
        "steps": [5000, 5000],
        "sleep_hours": [7.0, 7.0],
        "screen_time_hours": [3.0, 3.0],
        "deep_work_hours": [2.0, 2.0],
        "exercise_minutes": [30, 30]
    })
    file_path = tmp_path / "dup_data.csv"
    df.to_csv(file_path, index=False)
    loaded_df = load_data(file_path)
    assert len(loaded_df) == 1
