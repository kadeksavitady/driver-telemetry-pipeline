import duckdb
import pandas as pd

from src.ingestion.ingest import run_ingestion
from src.loading.load_warehouse import load_to_warehouse
from src.transformation.transform import run_transformation
from src.validation.validate import run_validation


def _write_sample_csv(path):
    dataframe = pd.DataFrame(
        [
            {
                "speed_kmph": 45.0,
                "accel_x": 0.2,
                "accel_y": 0.1,
                "brake_pressure": 10.0,
                "steering_angle": 1.5,
                "throttle": 40.0,
                "lane_deviation": 0.15,
                "phone_usage": 0,
                "headway_distance": 35.0,
                "reaction_time": 0.85,
                "behavior_label": "Safe",
            },
            {
                "speed_kmph": 82.0,
                "accel_x": 2.4,
                "accel_y": 0.6,
                "brake_pressure": 72.0,
                "steering_angle": -12.0,
                "throttle": 85.0,
                "lane_deviation": 0.55,
                "phone_usage": 0,
                "headway_distance": 11.0,
                "reaction_time": 0.52,
                "behavior_label": "Aggressive",
            },
            {
                "speed_kmph": 48.0,
                "accel_x": 0.4,
                "accel_y": 0.3,
                "brake_pressure": 35.0,
                "steering_angle": 8.0,
                "throttle": 50.0,
                "lane_deviation": 1.1,
                "phone_usage": 1,
                "headway_distance": 18.0,
                "reaction_time": 1.65,
                "behavior_label": "Distracted",
            },
        ]
    )
    dataframe.to_csv(path, index=False)


def test_ingestion_is_idempotent(tmp_path):
    source_csv = tmp_path / "raw.csv"
    bronze_dir = tmp_path / "bronze"
    _write_sample_csv(source_csv)

    first = run_ingestion(source_path=source_csv, output_dir=bronze_dir)
    second = run_ingestion(source_path=source_csv, output_dir=bronze_dir)

    assert first["status"] == "created"
    assert second["status"] == "skipped"
    assert first["batch_id"] == second["batch_id"]
    assert first["output_path"] == second["output_path"]
    assert len(list(bronze_dir.glob("*.parquet"))) == 1


def test_validation_is_idempotent(tmp_path):
    source_csv = tmp_path / "raw.csv"
    bronze_dir = tmp_path / "bronze"
    validated_dir = tmp_path / "validated"
    quarantine_dir = tmp_path / "quarantine"
    _write_sample_csv(source_csv)

    ingested = run_ingestion(source_path=source_csv, output_dir=bronze_dir)
    first = run_validation(
        input_path=ingested["output_path"],
        validated_dir=validated_dir,
        quarantine_dir=quarantine_dir,
    )
    second = run_validation(
        input_path=ingested["output_path"],
        validated_dir=validated_dir,
        quarantine_dir=quarantine_dir,
    )

    assert first["status"] == "created"
    assert second["status"] == "skipped"
    assert first["valid_path"] == second["valid_path"]
    assert len(list(validated_dir.glob("*.parquet"))) == 1


def test_transformation_is_idempotent(tmp_path):
    source_csv = tmp_path / "raw.csv"
    bronze_dir = tmp_path / "bronze"
    validated_dir = tmp_path / "validated"
    quarantine_dir = tmp_path / "quarantine"
    silver_dir = tmp_path / "silver"
    _write_sample_csv(source_csv)

    ingested = run_ingestion(source_path=source_csv, output_dir=bronze_dir)
    validated = run_validation(
        input_path=ingested["output_path"],
        validated_dir=validated_dir,
        quarantine_dir=quarantine_dir,
    )
    first = run_transformation(
        input_path=validated["valid_path"],
        output_dir=silver_dir,
    )
    second = run_transformation(
        input_path=validated["valid_path"],
        output_dir=silver_dir,
    )

    assert first["status"] == "created"
    assert second["status"] == "skipped"
    assert first["total_records"] == second["total_records"] == 3
    assert len(list(silver_dir.glob("*.parquet"))) == 1


def test_loading_is_idempotent_in_duckdb(tmp_path):
    source_csv = tmp_path / "raw.csv"
    bronze_dir = tmp_path / "bronze"
    validated_dir = tmp_path / "validated"
    quarantine_dir = tmp_path / "quarantine"
    silver_dir = tmp_path / "silver"
    db_path = tmp_path / "warehouse" / "test.duckdb"
    _write_sample_csv(source_csv)

    ingested = run_ingestion(source_path=source_csv, output_dir=bronze_dir)
    validated = run_validation(
        input_path=ingested["output_path"],
        validated_dir=validated_dir,
        quarantine_dir=quarantine_dir,
    )
    transformed = run_transformation(
        input_path=validated["valid_path"],
        output_dir=silver_dir,
    )

    first = load_to_warehouse(
        source_path=transformed["output_path"],
        database_path=db_path,
    )
    second = load_to_warehouse(
        source_path=transformed["output_path"],
        database_path=db_path,
    )

    assert first["row_count"] == 3
    assert second["row_count"] == 3

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        fact_count = con.execute(
            "SELECT COUNT(*) FROM fact_driving_observation"
        ).fetchone()[0]
        distinct_obs = con.execute(
            "SELECT COUNT(DISTINCT observation_key) "
            "FROM fact_driving_observation"
        ).fetchone()[0]
        batch_count = con.execute(
            "SELECT COUNT(*) FROM dim_source_batch"
        ).fetchone()[0]
    finally:
        con.close()

    assert fact_count == 3
    assert distinct_obs == 3
    assert batch_count == 1
