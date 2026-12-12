import pandas as pd
import pytest

from src.loading.load_warehouse import (
    GRAVITY_MPS2,
    prepare_fact_dataframe,
    validate_silver_dataframe,
)


def silver_dataframe():
    checksum = "a" * 64

    metadata = {
        "batch_id": f"sha256_{checksum}",
        "source_file": "Driver_Behavior.csv",
        "source_checksum": checksum,
        "validation_input_checksum": "b" * 64,
        "transformation_input_checksum": "c" * 64,
        "transformation_version": "1.0.0",
        "ingestion_timestamp": "2026-12-12T10:00:00Z",
        "transformation_timestamp": "2026-12-12T10:05:00Z",
    }

    return pd.DataFrame([
        {
            **metadata,
            "speed_kmph": 36.0,
            "speed_mps": 10.0,
            "accel_x": 3.0,
            "accel_y": 4.0,
            "brake_pressure": 30.0,
            "steering_angle": 10.0,
            "throttle": 50.0,
            "lane_deviation": 0.2,
            "phone_usage": 0,
            "headway_distance": 20.0,
            "reaction_time": 1.0,
            "total_g_force": 5.0 / GRAVITY_MPS2,
            "time_headway_sec": 2.0,
            "speed_category": "Rendah",
            "behavior_label": "Safe",
            "source_row_number": 2,
        },
        {
            **metadata,
            "speed_kmph": 80.0,
            "speed_mps": 80.0 / 3.6,
            "accel_x": 0.0,
            "accel_y": GRAVITY_MPS2,
            "brake_pressure": 10.0,
            "steering_angle": -5.0,
            "throttle": 70.0,
            "lane_deviation": 0.4,
            "phone_usage": 1,
            "headway_distance": 40.0,
            "reaction_time": 1.5,
            "total_g_force": 1.0,
            "time_headway_sec": 1.8,
            "speed_category": "Tinggi",
            "behavior_label": "Aggressive",
            "source_row_number": 3,
        },
    ])


def test_validate_accepts_valid_silver():
    dataframe = silver_dataframe()

    result = validate_silver_dataframe(dataframe)

    assert result is None


def test_validate_rejects_missing_required_column():
    dataframe = silver_dataframe().drop(columns=["speed_mps"])

    with pytest.raises(ValueError, match="Kolom wajib"):
        validate_silver_dataframe(dataframe)


def test_validate_rejects_inconsistent_speed_mps():
    dataframe = silver_dataframe()
    dataframe.loc[0, "speed_mps"] = 99.0

    with pytest.raises(ValueError, match="speed_mps tidak konsisten"):
        validate_silver_dataframe(dataframe)


def test_prepare_fact_dataframe_maps_dimension_keys():
    dataframe = silver_dataframe()

    result = prepare_fact_dataframe(dataframe)

    assert result["behavior_key"].tolist() == [1, 2]
    assert result["speed_category_key"].tolist() == [1, 3]
    assert result["observation_key"].is_unique
    assert result["observation_key"].str.len().eq(64).all()

    assert result["behavior_key"].dtype == "int32"
    assert result["speed_category_key"].dtype == "int32"
