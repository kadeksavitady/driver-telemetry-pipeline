from __future__ import annotations

import argparse
import hashlib
import logging
import os
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from dotenv import load_dotenv

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def resolve_project_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


SILVER_DIR = resolve_project_path(
    os.getenv("SILVER_DATA_DIR", "data/silver")
)

WAREHOUSE_DIR = resolve_project_path(
    os.getenv("WAREHOUSE_DIR", "warehouse")
)

DUCKDB_PATH = resolve_project_path(
    os.getenv(
        "DUCKDB_PATH",
        "warehouse/driver_telemetry.duckdb"
    )
)


# ============================================================
# 2. LOGGING
# ============================================================

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 3. DATA CONTRACT
# ============================================================

REQUIRED_COLUMNS = {
    "speed_kmph",
    "accel_x",
    "accel_y",
    "brake_pressure",
    "steering_angle",
    "throttle",
    "lane_deviation",
    "phone_usage",
    "headway_distance",
    "reaction_time",
    "behavior_label",
    "source_row_number",
    "batch_id",
    "source_file",
    "source_checksum",
    "validation_input_checksum",
    "transformation_input_checksum",
    "transformation_version",
    "ingestion_timestamp",
    "transformation_timestamp",
    "speed_mps",
    "time_headway_sec",
    "total_g_force",
    "speed_category",
}

BEHAVIOR_KEY_MAP = {
    "Safe": 1,
    "Aggressive": 2,
    "Distracted": 3,
}

SPEED_CATEGORY_KEY_MAP = {
    "Rendah": 1,
    "Sedang": 2,
    "Tinggi": 3,
}

GRAVITY_MPS2 = 9.80665


# ============================================================
# 4. FIND SILVER DATA
# ============================================================

def find_silver_file() -> Path:
    files = sorted(
        SILVER_DIR.glob("driver_behavior_silver_*.parquet")
    )

    if len(files) != 1:
        raise ValueError(
            "Jumlah file Silver harus tepat satu. "
            f"Ditemukan: {len(files)} file."
        )

    return files[0]


# ============================================================
# 5. VALIDATE SILVER DATA
# ============================================================

def validate_silver_dataframe(df: pd.DataFrame) -> None:
    if df.empty:
        raise ValueError("Data Silver kosong.")

    missing_columns = REQUIRED_COLUMNS - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {sorted(missing_columns)}"
        )

    # Pastikan hanya ada satu batch dalam file.
    if df["batch_id"].nunique(dropna=False) != 1:
        raise ValueError("Ditemukan lebih dari satu batch ID.")

    batch_id = str(df["batch_id"].iloc[0])
    source_checksum = str(df["source_checksum"].iloc[0])

    if not re.fullmatch(r"[a-f0-9]{64}", source_checksum):
        raise ValueError("Format source checksum tidak valid.")

    if batch_id != f"sha256_{source_checksum}":
        raise ValueError("Batch ID tidak sesuai dengan source checksum.")

    # Metadata harus konsisten dalam satu batch.
    metadata_columns = [
        "source_file",
        "source_checksum",
        "validation_input_checksum",
        "transformation_input_checksum",
        "transformation_version",
        "ingestion_timestamp",
        "transformation_timestamp",
    ]

    for column in metadata_columns:
        if df[column].nunique(dropna=False) != 1:
            raise ValueError(
                f"Metadata {column} tidak konsisten."
            )

    for column in [
        "validation_input_checksum",
        "transformation_input_checksum",
    ]:
        value = str(df[column].iloc[0])

        if not re.fullmatch(r"[a-f0-9]{64}", value):
            raise ValueError(
                f"Format checksum {column} tidak valid."
            )

    # Pemeriksaan identitas setiap baris.
    if df["source_row_number"].isna().any():
        raise ValueError("source_row_number memiliki nilai kosong.")

    if df["source_row_number"].duplicated().any():
        raise ValueError("Ditemukan source_row_number duplikat.")

    # Label harus sesuai dengan data contract.
    if not df["behavior_label"].isin(
        BEHAVIOR_KEY_MAP.keys()
    ).all():
        raise ValueError("Ditemukan behavior_label yang tidak dikenal.")

    if not df["speed_category"].isin(
        SPEED_CATEGORY_KEY_MAP.keys()
    ).all():
        raise ValueError("Ditemukan speed_category yang tidak dikenal.")

    # Validasi nilai numerik.
    finite_columns = [
        "speed_kmph",
        "speed_mps",
        "accel_x",
        "accel_y",
        "brake_pressure",
        "steering_angle",
        "throttle",
        "lane_deviation",
        "phone_usage",
        "headway_distance",
        "reaction_time",
        "total_g_force",
    ]

    for column in finite_columns:
        values = pd.to_numeric(
            df[column],
            errors="raise"
        ).to_numpy(dtype="float64")

        if not np.isfinite(values).all():
            raise ValueError(
                f"Kolom {column} memiliki nilai kosong atau tidak finite."
            )

    # time_headway_sec boleh NULL saat kendaraan berhenti.
    headway_values = pd.to_numeric(
        df["time_headway_sec"],
        errors="raise"
    ).to_numpy(dtype="float64")

    if np.isinf(headway_values).any():
        raise ValueError(
            "time_headway_sec memiliki nilai tak hingga."
        )

    if not df["phone_usage"].isin([0, 1]).all():
        raise ValueError("phone_usage harus bernilai 0 atau 1.")

    if (df["speed_kmph"] < 0).any():
        raise ValueError("Ditemukan kecepatan negatif.")

    # Pastikan hasil fitur turunan konsisten.
    expected_speed_mps = df["speed_kmph"].to_numpy() / 3.6

    if not np.allclose(
        df["speed_mps"].to_numpy(),
        expected_speed_mps,
        rtol=1e-9,
        atol=1e-10,
    ):
        raise ValueError("Nilai speed_mps tidak konsisten.")

    expected_g_force = (
        np.hypot(
            df["accel_x"].to_numpy(),
            df["accel_y"].to_numpy(),
        )
        / GRAVITY_MPS2
    )

    if not np.allclose(
        df["total_g_force"].to_numpy(),
        expected_g_force,
        rtol=1e-9,
        atol=1e-10,
    ):
        raise ValueError("Nilai total_g_force tidak konsisten.")

    # Pastikan kategori sesuai dengan ambang transformasi.
    expected_category = pd.cut(
        df["speed_kmph"],
        bins=[-np.inf, 50, 70, np.inf],
        labels=["Rendah", "Sedang", "Tinggi"],
    ).astype(str)

    actual_category = df["speed_category"].astype(str)

    if not expected_category.equals(actual_category):
        raise ValueError(
            "speed_category tidak sesuai dengan aturan kategorisasi."
        )

    logger.info("Validasi data Silver berhasil.")
# ============================================================
# 6. CREATE STAR SCHEMA TABLES
# ============================================================

def create_tables(connection: duckdb.DuckDBPyConnection) -> None:

    connection.execute("""
        CREATE TABLE IF NOT EXISTS dim_behavior (
            behavior_key INTEGER PRIMARY KEY,
            behavior_label VARCHAR NOT NULL UNIQUE
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS dim_speed_category (
            speed_category_key INTEGER PRIMARY KEY,
            speed_category VARCHAR NOT NULL UNIQUE,
            lower_bound_exclusive_kmph DOUBLE,
            upper_bound_inclusive_kmph DOUBLE,
            category_definition VARCHAR NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS dim_source_batch (
            batch_id VARCHAR PRIMARY KEY,
            source_file VARCHAR NOT NULL,
            source_checksum VARCHAR NOT NULL,
            validation_input_checksum VARCHAR NOT NULL,
            transformation_input_checksum VARCHAR NOT NULL,
            transformation_version VARCHAR NOT NULL,
            ingestion_timestamp TIMESTAMPTZ NOT NULL,
            transformation_timestamp TIMESTAMPTZ NOT NULL,
            row_count BIGINT NOT NULL,
            loaded_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS fact_driving_observation (
            observation_key VARCHAR PRIMARY KEY,

            source_batch_key VARCHAR NOT NULL,
            source_row_number BIGINT NOT NULL,

            behavior_key INTEGER NOT NULL,
            speed_category_key INTEGER NOT NULL,

            speed_kmph DOUBLE NOT NULL,
            speed_mps DOUBLE NOT NULL,
            accel_x DOUBLE NOT NULL,
            accel_y DOUBLE NOT NULL,
            brake_pressure DOUBLE NOT NULL,
            steering_angle DOUBLE NOT NULL,
            throttle DOUBLE NOT NULL,
            lane_deviation DOUBLE NOT NULL,
            phone_usage SMALLINT NOT NULL,
            headway_distance DOUBLE NOT NULL,
            reaction_time DOUBLE NOT NULL,
            time_headway_sec DOUBLE,
            total_g_force DOUBLE NOT NULL,

            UNIQUE (source_batch_key, source_row_number),

            FOREIGN KEY (source_batch_key)
                REFERENCES dim_source_batch(batch_id),

            FOREIGN KEY (behavior_key)
                REFERENCES dim_behavior(behavior_key),

            FOREIGN KEY (speed_category_key)
                REFERENCES dim_speed_category(speed_category_key)
        )
    """)

    logger.info("Struktur Star Schema berhasil dibuat.")


# ============================================================
# 7. PREPARE FACT DATA
# ============================================================

def prepare_fact_dataframe(df: pd.DataFrame) -> pd.DataFrame:

    fact_df = df.copy()

    fact_df["behavior_key"] = (
        fact_df["behavior_label"]
        .map(BEHAVIOR_KEY_MAP)
    )

    fact_df["speed_category_key"] = (
        fact_df["speed_category"]
        .map(SPEED_CATEGORY_KEY_MAP)
    )

    if fact_df["behavior_key"].isna().any():
        raise ValueError("Gagal memetakan behavior_key.")

    if fact_df["speed_category_key"].isna().any():
        raise ValueError("Gagal memetakan speed_category_key.")

    batch_id = str(fact_df["batch_id"].iloc[0])

    fact_df["observation_key"] = [
        hashlib.sha256(
            f"{batch_id}:{int(row_number)}".encode()
        ).hexdigest()
        for row_number in fact_df["source_row_number"]
    ]

    fact_df["behavior_key"] = (
        fact_df["behavior_key"].astype("int32")
    )

    fact_df["speed_category_key"] = (
        fact_df["speed_category_key"].astype("int32")
    )

    fact_df["source_row_number"] = (
        fact_df["source_row_number"].astype("int64")
    )

    fact_df["phone_usage"] = (
        fact_df["phone_usage"].astype("int16")
    )

    return fact_df


# ============================================================
# 8. POPULATE DIMENSION TABLES
# ============================================================

def populate_static_dimensions(
    connection: duckdb.DuckDBPyConnection,
) -> None:

    behavior_rows = [
        (1, "Safe"),
        (2, "Aggressive"),
        (3, "Distracted"),
    ]

    connection.executemany("""
        INSERT INTO dim_behavior (
            behavior_key,
            behavior_label
        )
        VALUES (?, ?)
        ON CONFLICT DO NOTHING
    """, behavior_rows)

    speed_category_rows = [
        (
            1,
            "Rendah",
            None,
            50.0,
            "Kecepatan <= 50 km/jam",
        ),
        (
            2,
            "Sedang",
            50.0,
            70.0,
            "Kecepatan > 50 sampai 70 km/jam",
        ),
        (
            3,
            "Tinggi",
            70.0,
            None,
            "Kecepatan > 70 km/jam",
        ),
    ]

    connection.executemany("""
        INSERT INTO dim_speed_category (
            speed_category_key,
            speed_category,
            lower_bound_exclusive_kmph,
            upper_bound_inclusive_kmph,
            category_definition
        )
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT DO NOTHING
    """, speed_category_rows)

    logger.info("Tabel dimensi statis berhasil diisi.")


# ============================================================
# 9. POPULATE SOURCE BATCH DIMENSION
# ============================================================

def replace_source_batch_dimension(
    connection: duckdb.DuckDBPyConnection,
    df: pd.DataFrame,
) -> None:

    row = df.iloc[0]
    batch_id = str(row["batch_id"])

    connection.execute("""
        INSERT INTO dim_source_batch (
            batch_id,
            source_file,
            source_checksum,
            validation_input_checksum,
            transformation_input_checksum,
            transformation_version,
            ingestion_timestamp,
            transformation_timestamp,
            row_count
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (batch_id) DO NOTHING
    """, [
        batch_id,
        str(row["source_file"]),
        str(row["source_checksum"]),
        str(row["validation_input_checksum"]),
        str(row["transformation_input_checksum"]),
        str(row["transformation_version"]),
        pd.Timestamp(row["ingestion_timestamp"]).to_pydatetime(),
        pd.Timestamp(row["transformation_timestamp"]).to_pydatetime(),
        len(df),
    ])

    # Pastikan dimensi yang sudah ada konsisten dengan input.
    existing = connection.execute("""
        SELECT
            source_file,
            source_checksum,
            validation_input_checksum,
            transformation_input_checksum,
            transformation_version,
            row_count
        FROM dim_source_batch
        WHERE batch_id = ?
    """, [batch_id]).fetchone()

    expected = (
        str(row["source_file"]),
        str(row["source_checksum"]),
        str(row["validation_input_checksum"]),
        str(row["transformation_input_checksum"]),
        str(row["transformation_version"]),
        len(df),
    )

    if existing != expected:
        raise ValueError(
            "Metadata batch yang sudah ada tidak sesuai dengan input Silver."
        )

    logger.info("Dimensi source batch berhasil diverifikasi.")


# ============================================================
# 10. LOAD FACT TABLE
# ============================================================

def replace_fact_batch(
    connection: duckdb.DuckDBPyConnection,
    fact_df: pd.DataFrame,
    batch_id: str,
) -> None:

    # Hapus data batch sebelumnya agar proses idempotent.
    connection.execute("""
        DELETE FROM fact_driving_observation
        WHERE source_batch_key = ?
    """, [batch_id])

    connection.register("silver_batch_df", fact_df)

    connection.execute("""
        INSERT INTO fact_driving_observation (
            observation_key,
            source_batch_key,
            source_row_number,
            behavior_key,
            speed_category_key,
            speed_kmph,
            speed_mps,
            accel_x,
            accel_y,
            brake_pressure,
            steering_angle,
            throttle,
            lane_deviation,
            phone_usage,
            headway_distance,
            reaction_time,
            time_headway_sec,
            total_g_force
        )
        SELECT
            observation_key,
            batch_id,
            source_row_number,
            behavior_key,
            speed_category_key,
            speed_kmph,
            speed_mps,
            accel_x,
            accel_y,
            brake_pressure,
            steering_angle,
            throttle,
            lane_deviation,
            phone_usage,
            headway_distance,
            reaction_time,
            time_headway_sec,
            total_g_force
        FROM silver_batch_df
    """)

    connection.unregister("silver_batch_df")

    logger.info("Fact table berhasil diisi.")


# ============================================================
# 11. LOAD DATA TO DUCKDB
# ============================================================

def load_to_warehouse(
    source_path: Path,
    database_path: Path,
) -> dict:

    logger.info("=== MEMULAI DATA LOADING ===")

    df = pd.read_parquet(source_path)

    logger.info(
        "Input Silver: %s baris dan %s kolom.",
        len(df),
        len(df.columns),
    )

    validate_silver_dataframe(df)

    fact_df = prepare_fact_dataframe(df)

    batch_id = str(df["batch_id"].iloc[0])

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = duckdb.connect(str(database_path))

    try:
        create_tables(connection)

        connection.execute("BEGIN TRANSACTION")

        populate_static_dimensions(connection)


        replace_source_batch_dimension(connection, df)

        # Fungsi ini juga melakukan penghapusan batch lama.
        replace_fact_batch(connection, fact_df, batch_id)

        # Pemeriksaan sebelum commit.
        actual_rows = connection.execute("""
            SELECT COUNT(*)
            FROM fact_driving_observation
            WHERE source_batch_key = ?
        """, [batch_id]).fetchone()[0]

        unique_observations = connection.execute("""
            SELECT COUNT(DISTINCT observation_key)
            FROM fact_driving_observation
            WHERE source_batch_key = ?
        """, [batch_id]).fetchone()[0]

        if actual_rows != len(df):
            raise ValueError(
                f"Jumlah baris fact tidak sesuai: "
                f"{actual_rows} != {len(df)}"
            )

        if unique_observations != len(df):
            raise ValueError(
                "Ditemukan observation_key yang tidak unik."
            )

        connection.execute("COMMIT")

        logger.info("Transaksi loading berhasil di-commit.")

    except Exception:
        connection.execute("ROLLBACK")
        logger.exception("Data loading gagal. Transaksi dibatalkan.")
        raise

    finally:
        connection.close()

    return {
        "batch_id": batch_id,
        "row_count": len(df),
        "database_path": str(database_path),
    }


# ============================================================
# 12. MAIN EXECUTION
# ============================================================

def main() -> None:

    parser = argparse.ArgumentParser(
        description="Load Silver data into DuckDB Star Schema."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Path ke file Silver Parquet.",
    )

    parser.add_argument(
        "--database",
        type=Path,
        default=None,
        help="Path ke database DuckDB.",
    )

    args = parser.parse_args()

    source_path = args.input or find_silver_file()
    database_path = args.database or DUCKDB_PATH

    if not source_path.is_absolute():
        source_path = PROJECT_ROOT / source_path

    if not database_path.is_absolute():
        database_path = PROJECT_ROOT / database_path

    result = load_to_warehouse(
        source_path=source_path,
        database_path=database_path,
    )

    print("\n=== HASIL DATA LOADING ===")
    print("Status          : success")
    print("Batch ID        :", result["batch_id"])
    print("Jumlah Baris    :", result["row_count"])
    print("Database        :", result["database_path"])


if __name__ == "__main__":
    main()
