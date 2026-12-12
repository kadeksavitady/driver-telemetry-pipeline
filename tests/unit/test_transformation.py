import numpy as np
import pandas as pd
import pytest

from src.transformation.transform import (
    GRAVITY_MPS2,
    clean_dataframe,
    engineer_features,
)


def sample_dataframe():
    return pd.DataFrame({
        "speed_kmph": [36.0, 50.0, 70.0, 90.0],
        "accel_x": [3.0, 1.0, 2.0, 0.0],
        "accel_y": [4.0, 0.0, 0.0, 0.0],
        "brake_pressure": [30.0, 20.0, 40.0, 10.0],
        "steering_angle": [10.0, 5.0, 0.0, -5.0],
        "throttle": [50.0, 40.0, 60.0, 70.0],
        "lane_deviation": [0.2, 0.1, 0.3, 0.4],
        "phone_usage": [0, 1, 0, 1],
        "headway_distance": [20.0, 25.0, 30.0, 40.0],
        "reaction_time": [1.0, 1.2, 0.8, 1.5],
        "behavior_label": ["Safe", "Aggressive", "Safe", "Distracted"],
        "source_row_number": [2, 3, 4, 5],
    })


def test_clean_dataframe_standardizes_data():
    dataframe = sample_dataframe()
    dataframe.loc[0, "behavior_label"] = " Safe "

    result = clean_dataframe(dataframe)

    assert result.loc[0, "behavior_label"] == "Safe"
    assert result["phone_usage"].dtype == "int64"
    assert result["source_row_number"].is_unique


def test_clean_dataframe_rejects_unknown_label():
    dataframe = sample_dataframe()
    dataframe.loc[0, "behavior_label"] = "Unknown"

    with pytest.raises(ValueError, match="kategori"):
        clean_dataframe(dataframe)


def test_engineer_features_calculates_correctly():
    dataframe = sample_dataframe()

    result = engineer_features(dataframe)

    assert result.loc[0, "speed_mps"] == pytest.approx(10.0)
    assert result.loc[0, "time_headway_sec"] == pytest.approx(2.0)
    assert result.loc[0, "total_g_force"] == pytest.approx(
        5.0 / GRAVITY_MPS2
    )

    assert result["speed_category"].tolist() == [
        "Rendah",
        "Rendah",
        "Sedang",
        "Tinggi",
    ]


def test_engineer_features_zero_speed():
    dataframe = sample_dataframe()
    dataframe.loc[0, "speed_kmph"] = 0.0

    result = engineer_features(dataframe)

    assert result.loc[0, "speed_mps"] == 0.0
    assert np.isnan(result.loc[0, "time_headway_sec"])
