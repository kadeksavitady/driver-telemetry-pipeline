"""
Modul Data Transformation
-------------------------
Membersihkan data tervalidasi, membentuk fitur turunan,
dan menyimpan hasil pengolahan ke Silver Layer.

Fitur yang dihasilkan:
- speed_mps
- time_headway_sec
- total_g_force
- speed_category

Mendukung:
- Validated input checking
- Data cleaning
- Feature engineering
- Transformation metadata
- Idempotent execution
- Atomic Parquet writing
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import os
import re
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from dotenv import load_dotenv

# ============================================================
# 1. KONFIGURASI PROYEK
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")


def resolve_project_path(value: str) -> Path:
    """Mengubah path relatif menjadi path absolut proyek."""

    path = Path(value).expanduser()

    if path.is_absolute():
        return path

    return PROJECT_ROOT / path


VALIDATED_DIR = resolve_project_path(
    os.getenv("VALIDATED_DATA_DIR", "data/validated")
)

SILVER_DIR = resolve_project_path(
    os.getenv("SILVER_DATA_DIR", "data/silver")
)


# ============================================================
# 2. KONTRAK INPUT TRANSFORMASI
# ============================================================

SOURCE_COLUMNS = [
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
]

REQUIRED_METADATA = [
    "ingestion_timestamp",
    "batch_id",
    "source_file",
    "source_checksum",
    "source_row_number",
    "validation_input_checksum",
]

REQUIRED_INPUT_COLUMNS = (
    SOURCE_COLUMNS + REQUIRED_METADATA
)

NUMERIC_COLUMNS = [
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
]

ALLOWED_LABELS = {
    "Safe",
    "Aggressive",
    "Distracted",
}


# ============================================================
# 3. PARAMETER FEATURE ENGINEERING
# ============================================================

GRAVITY_MPS2 = 9.80665

SPEED_LOW_THRESHOLD = 50.0
SPEED_MEDIUM_THRESHOLD = 70.0

SPEED_CATEGORIES = [
    "Rendah",
    "Sedang",
    "Tinggi",
]

TRANSFORMATION_VERSION = "1.0.0"

# Asumsi kerja yang harus diverifikasi dengan dokumentasi
# sumber dataset sebelum dianggap sebagai satuan resmi.
ACCELERATION_UNIT_ASSUMPTION = "m/s2"
HEADWAY_DISTANCE_UNIT_ASSUMPTION = "meter"


# ============================================================
# 4. LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 5. IDENTIFIKASI FILE
# ============================================================

def calculate_sha256(file_path: Path) -> str:
    """Menghitung checksum SHA-256 sebuah file."""

    sha256_hash = hashlib.sha256()

    with file_path.open("rb") as file:
        while chunk := file.read(1024 * 1024):
            sha256_hash.update(chunk)

    return sha256_hash.hexdigest()


def discover_validated_file() -> Path:
    """Menemukan satu file hasil validasi."""

    files = sorted(
        VALIDATED_DIR.glob("driver_behavior_valid_*.parquet")
    )

    if not files:
        raise FileNotFoundError(
            "Tidak ditemukan file Parquet pada Validated Layer."
        )

    if len(files) > 1:
        raise ValueError(
            "Terdapat lebih dari satu file tervalidasi. "
            "Gunakan parameter --input untuk memilih batch."
        )

    return files[0]


# ============================================================
# 6. PEMERIKSAAN STRUKTUR INPUT
# ============================================================

def validate_input_structure(
    dataframe: pd.DataFrame,
) -> dict[str, str]:
    """
    Memastikan input berasal dari hasil validasi
    dan memiliki metadata batch yang konsisten.
    """

    if dataframe.empty:
        raise ValueError(
            "Data tervalidasi tidak memiliki baris."
        )

    missing_columns = (
        set(REQUIRED_INPUT_COLUMNS) - set(dataframe.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Kolom input tidak ditemukan: {sorted(missing_columns)}"
        )

    if not dataframe["source_row_number"].is_unique:
        raise ValueError(
            "source_row_number ditemukan duplikat."
        )

    metadata = {}

    for column in [
        "batch_id",
        "source_file",
        "source_checksum",
        "validation_input_checksum",
    ]:

        values = (
            dataframe[column]
            .dropna()
            .astype(str)
            .str.strip()
            .unique()
        )

        if len(values) != 1 or not values[0]:
            raise ValueError(
                f"Metadata {column} tidak konsisten."
            )

        metadata[column] = values[0]

    source_checksum = metadata["source_checksum"]

    if not re.fullmatch(r"[0-9a-f]{64}", source_checksum):
        raise ValueError(
            "source_checksum bukan format SHA-256 yang valid."
        )

    if metadata["batch_id"] != f"sha256_{source_checksum}":
        raise ValueError(
            "batch_id tidak sesuai dengan source_checksum."
        )

    return metadata
# ============================================================
# 7. CLEANING DATA
# ============================================================

def clean_dataframe(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """
    Melakukan pembersihan dasar pada data tervalidasi.

    Tidak menghapus outlier berdasarkan batas yang
    belum terverifikasi.
    """

    result = dataframe.copy()

    # Memastikan atribut numerik tetap memiliki
    # representasi numerik yang sesuai.
    for column in NUMERIC_COLUMNS:

        result[column] = pd.to_numeric(
            result[column],
            errors="raise",
        )

        values = result[column].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError(
                f"Nilai tidak finite ditemukan pada {column}."
            )

    # Menstandarkan penulisan label.
    result["behavior_label"] = (
        result["behavior_label"]
        .astype("string")
        .str.strip()
    )

    if not result["behavior_label"].isin(ALLOWED_LABELS).all():
        raise ValueError(
            "Ditemukan kategori behavior_label yang tidak dikenal."
        )

    result["behavior_label"] = (
        result["behavior_label"].astype("object")
    )

    # Memastikan phone_usage berupa bilangan bulat.
    if not result["phone_usage"].isin([0, 1]).all():
        raise ValueError(
            "phone_usage harus bernilai 0 atau 1."
        )

    result["phone_usage"] = (
        result["phone_usage"].astype("int64")
    )

    # Memeriksa ulang identitas setiap observasi.
    if not result["source_row_number"].is_unique:
        raise ValueError(
            "Ditemukan source_row_number duplikat."
        )

    logger.info(
        "Pembersihan dasar berhasil dilakukan."
    )

    return result


# ============================================================
# 8. FEATURE ENGINEERING
# ============================================================

def engineer_features(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """
    Membentuk empat fitur turunan:

    1. speed_mps
    2. time_headway_sec
    3. total_g_force
    4. speed_category
    """

    result = dataframe.copy()

    # --------------------------------------------------------
    # 8.1 Konversi kecepatan km/jam menjadi m/s
    # --------------------------------------------------------

    result["speed_mps"] = (
        result["speed_kmph"] / 3.6
    )

    # --------------------------------------------------------
    # 8.2 Perhitungan time headway
    # --------------------------------------------------------

    # Asumsi:
    # headway_distance menggunakan satuan meter.
    # Perhitungan hanya dilakukan ketika kecepatan positif.

    time_headway = pd.Series(
        np.nan,
        index=result.index,
        dtype="float64",
    )

    moving_mask = result["speed_mps"] > 0

    time_headway.loc[moving_mask] = (
        result.loc[moving_mask, "headway_distance"]
        / result.loc[moving_mask, "speed_mps"]
    )

    result["time_headway_sec"] = time_headway

    # --------------------------------------------------------
    # 8.3 Perhitungan besar percepatan dalam satuan g
    # --------------------------------------------------------

    # Asumsi:
    # accel_x dan accel_y menggunakan satuan m/s².

    acceleration_magnitude = np.hypot(
        result["accel_x"],
        result["accel_y"],
    )

    result["total_g_force"] = (
        acceleration_magnitude / GRAVITY_MPS2
    )

    # --------------------------------------------------------
    # 8.4 Pengelompokan kategori kecepatan
    # --------------------------------------------------------

    result["speed_category"] = pd.cut(
        result["speed_kmph"],
        bins=[
            -np.inf,
            SPEED_LOW_THRESHOLD,
            SPEED_MEDIUM_THRESHOLD,
            np.inf,
        ],
        labels=SPEED_CATEGORIES,
        include_lowest=True,
        right=True,
    ).astype("string").astype("object")

    # --------------------------------------------------------
    # 8.5 Pemeriksaan hasil fitur turunan
    # --------------------------------------------------------

    derived_numeric_columns = [
        "speed_mps",
        "total_g_force",
    ]

    for column in derived_numeric_columns:

        values = result[column].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError(
                f"Hasil feature engineering tidak valid: {column}"
            )

    # Time headway boleh kosong hanya pada kecepatan nol.
    invalid_headway = (
        result["speed_mps"].gt(0)
        & result["time_headway_sec"].isna()
    )

    if invalid_headway.any():
        raise ValueError(
            "time_headway_sec tidak berhasil dihitung "
            "pada observasi dengan kecepatan positif."
        )

    logger.info(
        "Feature engineering berhasil dilakukan."
    )

    logger.info(
        "Fitur turunan: speed_mps, time_headway_sec, "
        "total_g_force, speed_category."
    )

    return result


# ============================================================
# 9. TRANSFORMATION METADATA
# ============================================================

def add_transformation_metadata(
    dataframe: pd.DataFrame,
    input_checksum: str,
) -> pd.DataFrame:
    """
    Menambahkan metadata teknis transformasi.
    """

    result = dataframe.copy()

    result["transformation_timestamp"] = (
        pd.Timestamp.now(tz="UTC")
    )

    result["transformation_input_checksum"] = (
        input_checksum
    )

    result["transformation_version"] = (
        TRANSFORMATION_VERSION
    )

    return result


# ============================================================
# 10. ATOMIC PARQUET STORAGE
# ============================================================

def save_parquet_atomic(
    dataframe: pd.DataFrame,
    output_path: Path,
) -> None:
    """
    Menyimpan Parquet melalui file sementara,
    kemudian mengganti file tujuan.
    """

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = output_path.with_name(
        f".{output_path.stem}.{uuid.uuid4().hex}.tmp.parquet"
    )

    try:
        dataframe.to_parquet(
            temporary_path,
            engine="pyarrow",
            compression="snappy",
            index=False,
        )

        os.replace(
            temporary_path,
            output_path,
        )

        logger.info(
            "File Silver berhasil disimpan: %s",
            output_path,
        )

    except Exception:
        if temporary_path.exists():
            temporary_path.unlink()

        raise
# ============================================================
# 11. PEMERIKSAAN IDEMPOTENCY
# ============================================================

def is_existing_output_valid(
    output_path: Path,
    expected_input_checksum: str,
    expected_source_checksum: str,
    expected_batch_id: str,
    expected_row_count: int,
) -> bool:
    """
    Memeriksa apakah hasil transformasi sebelumnya
    sudah tersedia dan sesuai dengan input.

    Output dapat dilewati jika:
    - File Parquet dapat dibaca.
    - Jumlah baris sesuai.
    - Identitas batch sesuai.
    - Checksum input sesuai.
    - Versi transformasi sesuai.
    - Fitur turunan tersedia dan valid.
    """

    if not output_path.is_file():
        return False

    try:
        dataframe = pd.read_parquet(output_path)

        required_output_columns = [
            "source_row_number",
            "batch_id",
            "source_checksum",
            "transformation_input_checksum",
            "transformation_version",
            "transformation_timestamp",
            "speed_mps",
            "time_headway_sec",
            "total_g_force",
            "speed_category",
        ]

        if not set(required_output_columns).issubset(
            dataframe.columns
        ):
            return False

        if len(dataframe) != expected_row_count:
            return False

        if not dataframe["source_row_number"].is_unique:
            return False

        if not dataframe["batch_id"].eq(expected_batch_id).all():
            return False

        if not dataframe["source_checksum"].eq(
            expected_source_checksum
        ).all():
            return False

        if not dataframe["transformation_input_checksum"].eq(
            expected_input_checksum
        ).all():
            return False

        if not dataframe["transformation_version"].eq(
            TRANSFORMATION_VERSION
        ).all():
            return False

        if not dataframe["transformation_timestamp"].notna().all():
            return False

        if not dataframe["speed_category"].isin(
            SPEED_CATEGORIES
        ).all():
            return False

        for column in ["speed_mps", "total_g_force"]:

            values = dataframe[column].to_numpy(dtype=float)

            if not np.isfinite(values).all():
                return False

        moving = dataframe["speed_mps"] > 0

        if dataframe.loc[
            moving, "time_headway_sec"
        ].isna().any():
            return False

        headway_values = dataframe.loc[
            moving, "time_headway_sec"
        ].to_numpy(dtype=float)

        if not np.isfinite(headway_values).all():
            return False

        stationary = ~moving

        return not dataframe.loc[
            stationary, "time_headway_sec"
        ].notna().any()

    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Hasil transformasi sebelumnya tidak valid: %s",
            error,
        )

        return False


# ============================================================
# 12. PROSES UTAMA TRANSFORMASI
# ============================================================

def run_transformation(
    input_path: Path | str | None = None,
    output_dir: Path | str = SILVER_DIR,
) -> dict[str, Any]:
    """
    Menjalankan keseluruhan proses transformasi.

    Tahapan:
    1. Menentukan file input.
    2. Menghitung checksum input.
    3. Membaca Parquet tervalidasi.
    4. Memeriksa struktur dan metadata.
    5. Memeriksa idempotency.
    6. Melakukan cleaning.
    7. Membentuk fitur turunan.
    8. Menambahkan metadata transformasi.
    9. Menyimpan hasil ke Silver Layer.
    """

    logger.info("=== MEMULAI DATA TRANSFORMATION ===")

    # --------------------------------------------------------
    # 12.1 Menentukan file input
    # --------------------------------------------------------

    if input_path is None:

        validated_path = discover_validated_file()

    else:

        validated_path = Path(input_path).expanduser()

        if not validated_path.is_absolute():
            validated_path = PROJECT_ROOT / validated_path

    output_dir = Path(output_dir).expanduser()

    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    if not validated_path.is_file():
        raise FileNotFoundError(
            f"File validasi tidak ditemukan: {validated_path}"
        )

    # --------------------------------------------------------
    # 12.2 Menghitung checksum input
    # --------------------------------------------------------

    input_checksum = calculate_sha256(validated_path)

    logger.info(
        "Checksum input: %s",
        input_checksum,
    )

    # --------------------------------------------------------
    # 12.3 Membaca Parquet tervalidasi
    # --------------------------------------------------------

    dataframe = pd.read_parquet(validated_path)

    logger.info(
        "Input: %s baris dan %s kolom.",
        len(dataframe),
        len(dataframe.columns),
    )

    # --------------------------------------------------------
    # 12.4 Memeriksa struktur dan metadata
    # --------------------------------------------------------

    metadata = validate_input_structure(dataframe)

    batch_id = metadata["batch_id"]
    source_checksum = metadata["source_checksum"]

    output_filename = (
        f"driver_behavior_silver_{source_checksum[:16]}.parquet"
    )

    output_path = output_dir / output_filename

    # --------------------------------------------------------
    # 12.5 Pemeriksaan idempotency
    # --------------------------------------------------------

    if is_existing_output_valid(
        output_path=output_path,
        expected_input_checksum=input_checksum,
        expected_source_checksum=source_checksum,
        expected_batch_id=batch_id,
        expected_row_count=len(dataframe),
    ):

        existing = pd.read_parquet(output_path)

        logger.info(
            "Batch sudah berhasil ditransformasikan sebelumnya."
        )

        logger.info(
            "Tidak membuat ulang hasil transformasi."
        )

        return {
            "status": "skipped",
            "batch_id": batch_id,
            "total_records": len(existing),
            "output_path": str(output_path),
        }

    # --------------------------------------------------------
    # 12.6 Cleaning
    # --------------------------------------------------------

    cleaned_data = clean_dataframe(dataframe)

    # --------------------------------------------------------
    # 12.7 Feature engineering
    # --------------------------------------------------------

    transformed_data = engineer_features(cleaned_data)

    # --------------------------------------------------------
    # 12.8 Menambahkan metadata transformasi
    # --------------------------------------------------------

    transformed_data = add_transformation_metadata(
        dataframe=transformed_data,
        input_checksum=input_checksum,
    )

    # --------------------------------------------------------
    # 12.9 Menyimpan hasil ke Silver Layer
    # --------------------------------------------------------

    save_parquet_atomic(
        dataframe=transformed_data,
        output_path=output_path,
    )

    logger.info("=== DATA TRANSFORMATION BERHASIL ===")

    return {
        "status": "created",
        "batch_id": batch_id,
        "total_records": len(transformed_data),
        "total_columns": len(transformed_data.columns),
        "output_path": str(output_path),
    }


# ============================================================
# 13. EKSEKUSI MELALUI TERMINAL
# ============================================================

def main() -> int:
    """Antarmuka untuk menjalankan transformasi."""

    parser = argparse.ArgumentParser(
        description="Modul transformasi Driver Telemetry Pipeline."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Lokasi file Parquet hasil validasi.",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=SILVER_DIR,
        help="Direktori penyimpanan Silver Parquet.",
    )

    args = parser.parse_args()

    try:

        result = run_transformation(
            input_path=args.input,
            output_dir=args.output_dir,
        )

        print("\n=== HASIL DATA TRANSFORMATION ===")

        print(f"Status          : {result['status']}")
        print(f"Batch ID        : {result['batch_id']}")
        print(f"Jumlah Baris    : {result['total_records']}")

        if "total_columns" in result:
            print(f"Jumlah Kolom    : {result['total_columns']}")

        print(f"Output Parquet  : {result['output_path']}")

        return 0

    except Exception:
        logger.exception("Data transformation gagal.")

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
