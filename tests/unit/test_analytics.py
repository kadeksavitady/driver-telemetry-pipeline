import duckdb
import pandas as pd

from src.analytics import eda


def sample_eda_dataframe():
    return pd.DataFrame({
        "behavior_label": [
            "Safe", "Safe",
            "Aggressive", "Aggressive",
            "Distracted", "Distracted",
        ],
        "speed_category": [
            "Rendah", "Sedang",
            "Sedang", "Tinggi",
            "Rendah", "Sedang",
        ],
        "phone_usage": [0, 0, 0, 0, 1, 1],
        "speed_kmph": [40.0, 60.0, 65.0, 90.0, 45.0, 55.0],
        "total_g_force": [0.05, 0.06, 0.20, 0.30, 0.09, 0.10],
        "brake_pressure": [10.0, 15.0, 50.0, 80.0, 35.0, 45.0],
        "lane_deviation": [0.1, 0.2, 0.4, 0.6, 1.0, 1.2],
        "reaction_time": [0.8, 0.9, 0.5, 0.6, 1.5, 1.7],
        "headway_distance": [35.0, 38.0, 12.0, 10.0, 20.0, 22.0],
    })


def test_load_data_from_duckdb(tmp_path, monkeypatch):
    db_path = tmp_path / "test.duckdb"
    dataframe = sample_eda_dataframe()

    behavior_keys = {
        "Safe": 1,
        "Aggressive": 2,
        "Distracted": 3,
    }

    speed_keys = {
        "Rendah": 1,
        "Sedang": 2,
        "Tinggi": 3,
    }

    fact = dataframe.drop(
        columns=["behavior_label", "speed_category"]
    ).copy()

    # Mapping key diambil dari dataframe sebelum kolom label dihapus.
    fact["behavior_key"] = (
        dataframe["behavior_label"].map(behavior_keys)
    )
    fact["speed_category_key"] = (
        dataframe["speed_category"].map(speed_keys)
    )

    con = duckdb.connect(str(db_path))

    con.register("fact_data", fact)
    con.execute("""
        CREATE TABLE fact_driving_observation AS
        SELECT * FROM fact_data
    """)

    con.execute("""
        CREATE TABLE dim_behavior (
            behavior_key INTEGER,
            behavior_label VARCHAR
        )
    """)

    con.execute("""
        INSERT INTO dim_behavior VALUES
        (1, 'Safe'),
        (2, 'Aggressive'),
        (3, 'Distracted')
    """)

    con.execute("""
        CREATE TABLE dim_speed_category (
            speed_category_key INTEGER,
            speed_category VARCHAR
        )
    """)

    con.execute("""
        INSERT INTO dim_speed_category VALUES
        (1, 'Rendah'),
        (2, 'Sedang'),
        (3, 'Tinggi')
    """)

    con.close()

    monkeypatch.setattr(eda, "DB_PATH", db_path)

    result = eda.load_data()

    assert len(result) == 6
    assert "behavior_label" in result.columns
    assert "speed_category" in result.columns


def test_create_summaries(tmp_path, monkeypatch):
    dataframe = sample_eda_dataframe()

    monkeypatch.setattr(eda, "REPORT_DIR", tmp_path)

    eda.create_summaries(dataframe)

    expected_files = [
        "eda_behavior_distribution.csv",
        "eda_speed_category.csv",
        "eda_phone_usage.csv",
        "eda_feature_summary.csv",
    ]

    for filename in expected_files:
        assert (tmp_path / filename).is_file()


def test_create_summaries_preserves_behavior_distribution(
    tmp_path, monkeypatch
):
    dataframe = sample_eda_dataframe()

    monkeypatch.setattr(eda, "REPORT_DIR", tmp_path)

    eda.create_summaries(dataframe)

    result = pd.read_csv(
        tmp_path / "eda_behavior_distribution.csv"
    )

    assert result["total_observations"].sum() == 6
    assert set(result["behavior_label"]) == {
        "Safe",
        "Aggressive",
        "Distracted",
    }


def test_plot_functions_create_images(tmp_path, monkeypatch):
    dataframe = sample_eda_dataframe()

    monkeypatch.setattr(eda, "FIGURE_DIR", tmp_path)

    eda.plot_behavior_distribution(dataframe)
    eda.plot_speed_category(dataframe)
    eda.plot_feature_boxplots(dataframe)
    eda.plot_phone_usage(dataframe)

    expected_files = [
        "behavior_distribution.png",
        "speed_category_by_behavior.png",
        "driving_feature_boxplots.png",
        "phone_usage_by_behavior.png",
    ]

    for filename in expected_files:
        output = tmp_path / filename

        assert output.is_file()
        assert output.stat().st_size > 0
