"""
Modul Data Validation
---------------------
Memeriksa struktur dan kualitas data Bronze,
memisahkan data valid dan tidak valid,
serta mempertahankan informasi untuk data lineage.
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


BRONZE_DIR = resolve_project_path(
    os.getenv("BRONZE_DATA_DIR", "data/bronze")
)

VALIDATED_DIR = resolve_project_path(
    os.getenv("VALIDATED_DATA_DIR", "data/validated")
)

QUARANTINE_DIR = resolve_project_path(
    os.getenv("QUARANTINE_DATA_DIR", "data/quarantine")
)


# ============================================================
# 2. KONTRAK DATA
# ============================================================

REQUIRED_COLUMNS = [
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

METADATA_COLUMNS = [
    "ingestion_timestamp",
    "batch_id",
    "source_file",
    "source_checksum",
]

EXPECTED_BRONZE_COLUMNS = (
    REQUIRED_COLUMNS + METADATA_COLUMNS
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
# 3. LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 4. FILE IDENTIFICATION
# ============================================================

def calculate_sha256(file_path: Path) -> str:
    """Menghitung checksum SHA-256 sebuah file."""

    sha256_hash = hashlib.sha256()

    with file_path.open("rb") as file:
        while chunk := file.read(1024 * 1024):
            sha256_hash.update(chunk)

    return sha256_hash.hexdigest()


def discover_bronze_file() -> Path:
    """
    Menemukan file Parquet Bronze.

    Jika terdapat lebih dari satu batch,
    pengguna harus menentukan file input secara eksplisit.
    """

    files = sorted(BRONZE_DIR.glob("*.parquet"))

    if not files:
        raise FileNotFoundError(
            "Tidak ditemukan file Parquet pada Bronze Layer."
        )

    if len(files) > 1:
        raise ValueError(
            "Terdapat lebih dari satu file Bronze. "
            "Gunakan parameter --input untuk menentukan batch."
        )

    return files[0]


# ============================================================
# 5. PEMERIKSAAN SKEMA DAN METADATA BATCH
# ============================================================

def validate_batch_metadata(
    dataframe: pd.DataFrame,
) -> dict[str, str]:
    """
    Memeriksa skema Bronze dan konsistensi metadata batch.

    Satu file Bronze hanya boleh merepresentasikan
    satu batch ingestion.
    """

    actual_columns = set(dataframe.columns)
    expected_columns = set(EXPECTED_BRONZE_COLUMNS)

    missing_columns = expected_columns - actual_columns
    unexpected_columns = actual_columns - expected_columns

    if missing_columns:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {sorted(missing_columns)}"
        )

    if unexpected_columns:
        raise ValueError(
            f"Kolom tidak sesuai kontrak Bronze: "
            f"{sorted(unexpected_columns)}"
        )

    metadata_values = {}

    for column in ["batch_id", "source_file", "source_checksum"]:

        values = (
            dataframe[column]
            .dropna()
            .astype(str)
            .str.strip()
            .unique()
        )

        if len(values) != 1 or not values[0]:
            raise ValueError(
                f"Metadata {column} tidak konsisten "
                "atau tidak tersedia."
            )

        metadata_values[column] = values[0]

    checksum = metadata_values["source_checksum"]

    if not re.fullmatch(r"[0-9a-f]{64}", checksum):
        raise ValueError(
            "Format source_checksum bukan SHA-256 yang valid."
        )

    expected_batch_id = f"sha256_{checksum}"

    if metadata_values["batch_id"] != expected_batch_id:
        raise ValueError(
            "batch_id tidak sesuai dengan source_checksum."
        )

    return metadata_values


# ============================================================
# 6. MENAMBAHKAN ALASAN PENOLAKAN
# ============================================================

def add_rejection(
    rejection_reasons: list[list[str]],
    mask: pd.Series,
    reason: str,
) -> None:
    """
    Menambahkan alasan penolakan pada setiap baris
    yang memenuhi kondisi tertentu.
    """

    mask = pd.Series(mask).fillna(False)

    for position in np.flatnonzero(mask.to_numpy(dtype=bool)):
        rejection_reasons[position].append(reason)
# ============================================================
# 7. VALIDASI DATAFRAME
# ============================================================

def validate_dataframe(
    dataframe: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """
    Melakukan validasi kualitas data pada setiap baris.

    Menghasilkan:
    - DataFrame valid.
    - DataFrame quarantine.
    - Ringkasan hasil validasi.
    """

    dataframe = dataframe.copy().reset_index(drop=True)

    if dataframe.empty:
        raise ValueError("Data Bronze tidak memiliki baris data.")

    # Nomor baris dimulai dari 2 karena baris pertama CSV
    # merupakan header.
    dataframe.insert(
        0,
        "source_row_number",
        np.arange(2, len(dataframe) + 2, dtype=np.int64),
    )

    rejection_reasons: list[list[str]] = [
        [] for _ in range(len(dataframe))
    ]

    # --------------------------------------------------------
    # 7.1 Memeriksa duplikasi baris sumber
    # --------------------------------------------------------

    duplicate_mask = dataframe[
        REQUIRED_COLUMNS
    ].duplicated(keep="first")

    add_rejection(
        rejection_reasons,
        duplicate_mask,
        "duplicate_record",
    )

    # --------------------------------------------------------
    # 7.2 Memeriksa kolom numerik
    # --------------------------------------------------------

    for column in NUMERIC_COLUMNS:

        original_values = dataframe[column]

        missing_mask = original_values.isna()

        add_rejection(
            rejection_reasons,
            missing_mask,
            f"missing_value:{column}",
        )

        converted = pd.to_numeric(
            original_values,
            errors="coerce",
        ).astype("float64")

        invalid_numeric_mask = (
            converted.isna() & ~missing_mask
        )

        add_rejection(
            rejection_reasons,
            invalid_numeric_mask,
            f"invalid_numeric:{column}",
        )

        non_finite_mask = (
            converted.notna()
            & ~np.isfinite(converted)
        )

        add_rejection(
            rejection_reasons,
            non_finite_mask,
            f"non_finite_value:{column}",
        )

        dataframe[column] = converted

    # --------------------------------------------------------
    # 7.3 Memeriksa nilai phone_usage
    # --------------------------------------------------------

    invalid_phone_usage = (
        dataframe["phone_usage"].notna()
        & ~dataframe["phone_usage"].isin([0, 1])
    )

    add_rejection(
        rejection_reasons,
        invalid_phone_usage,
        "invalid_binary_value:phone_usage",
    )

    # --------------------------------------------------------
    # 7.4 Memeriksa nilai yang tidak boleh negatif
    # --------------------------------------------------------

    non_negative_columns = [
        "speed_kmph",
        "brake_pressure",
        "throttle",
        "headway_distance",
    ]

    for column in non_negative_columns:

        negative_mask = (
            dataframe[column].notna()
            & (dataframe[column] < 0)
        )

        add_rejection(
            rejection_reasons,
            negative_mask,
            f"negative_value:{column}",
        )

    # Waktu reaksi harus lebih besar dari nol.
    invalid_reaction_time = (
        dataframe["reaction_time"].notna()
        & (dataframe["reaction_time"] <= 0)
    )

    add_rejection(
        rejection_reasons,
        invalid_reaction_time,
        "invalid_reaction_time",
    )

    # --------------------------------------------------------
    # 7.5 Memeriksa kategori behavior_label
    # --------------------------------------------------------

    labels = (
        dataframe["behavior_label"]
        .astype("string")
        .str.strip()
    )

    missing_label = (
        labels.isna()
        | labels.eq("").fillna(False)
    )

    add_rejection(
        rejection_reasons,
        missing_label,
        "missing_value:behavior_label",
    )

    invalid_label = (
        labels.notna()
        & ~labels.isin(ALLOWED_LABELS)
    )

    add_rejection(
        rejection_reasons,
        invalid_label,
        "invalid_category:behavior_label",
    )

    dataframe["behavior_label"] = labels.astype("object")

    # --------------------------------------------------------
    # 7.6 Memeriksa metadata ingestion
    # --------------------------------------------------------

    for column in ["batch_id", "source_file", "source_checksum"]:

        values = (
            dataframe[column]
            .astype("string")
            .str.strip()
        )

        missing_metadata = (
            values.isna()
            | values.eq("").fillna(False)
        )

        add_rejection(
            rejection_reasons,
            missing_metadata,
            f"missing_metadata:{column}",
        )

        dataframe[column] = values.astype("object")

    # --------------------------------------------------------
    # 7.7 Memeriksa timestamp ingestion
    # --------------------------------------------------------

    original_timestamps = dataframe["ingestion_timestamp"]

    missing_timestamp = original_timestamps.isna()

    add_rejection(
        rejection_reasons,
        missing_timestamp,
        "missing_metadata:ingestion_timestamp",
    )

    parsed_timestamps = pd.to_datetime(
        original_timestamps,
        errors="coerce",
        utc=True,
    )

    invalid_timestamp = (
        parsed_timestamps.isna()
        & ~missing_timestamp
    )

    add_rejection(
        rejection_reasons,
        invalid_timestamp,
        "invalid_timestamp:ingestion_timestamp",
    )

    dataframe["ingestion_timestamp"] = parsed_timestamps

    # --------------------------------------------------------
    # 7.8 Membentuk hasil validasi
    # --------------------------------------------------------

    rejected_mask = np.array(
        [len(reasons) > 0 for reasons in rejection_reasons],
        dtype=bool,
    )

    valid_dataframe = dataframe.loc[
        ~rejected_mask
    ].copy()

    quarantine_dataframe = dataframe.loc[
        rejected_mask
    ].copy()

    # Mengubah phone_usage menjadi integer pada data valid.
    if not valid_dataframe.empty:
        valid_dataframe["phone_usage"] = (
            valid_dataframe["phone_usage"].astype("int64")
        )

    # Menambahkan alasan penolakan.
    quarantine_dataframe["rejection_reason"] = [
        "; ".join(rejection_reasons[position])
        for position in np.flatnonzero(rejected_mask)
    ]

    # --------------------------------------------------------
    # 7.9 Ringkasan hasil validasi
    # --------------------------------------------------------

    summary = {
        "total_records": len(dataframe),
        "valid_records": len(valid_dataframe),
        "rejected_records": len(quarantine_dataframe),
        "duplicate_records": int(duplicate_mask.sum()),
    }

    logger.info("=== HASIL VALIDASI DATA ===")
    logger.info("Total data       : %s", summary["total_records"])
    logger.info("Data valid       : %s", summary["valid_records"])
    logger.info("Data ditolak     : %s", summary["rejected_records"])
    logger.info("Duplikasi        : %s", summary["duplicate_records"])

    return (
        valid_dataframe,
        quarantine_dataframe,
        summary,
    )
# ============================================================
# 8. PENYIMPANAN PARQUET SECARA ATOMIK
# ============================================================

def save_parquet_atomic(
    dataframe: pd.DataFrame,
    output_path: Path,
) -> None:
    """
    Menyimpan DataFrame menggunakan file sementara,
    kemudian mengganti file tujuan secara atomik.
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
            "File berhasil disimpan: %s",
            output_path,
        )

    except Exception:
        if temporary_path.exists():
            temporary_path.unlink()

        raise


# ============================================================
# 9. PEMERIKSAAN IDEMPOTENCY
# ============================================================

def outputs_already_valid(
    valid_path: Path,
    quarantine_path: Path,
    expected_checksum: str,
    expected_input_checksum: str,
    expected_batch_id: str,
    expected_total_rows: int,
) -> bool:
    """
    Memeriksa apakah hasil validasi sebelumnya
    sudah lengkap dan sesuai dengan input Bronze.

    Output dianggap valid jika:
    - Kedua file tersedia.
    - Jumlah baris sama dengan input.
    - Semua nomor baris sumber tercatat tepat sekali.
    - Batch dan checksum sesuai.
    - Quarantine memiliki rejection_reason.
    """

    if not valid_path.is_file() or not quarantine_path.is_file():
        return False

    metadata_columns = [
        "source_row_number",
        "batch_id",
        "source_checksum",
        "validation_input_checksum",
    ]

    try:
        valid_data = pd.read_parquet(
            valid_path,
            columns=metadata_columns,
        )

        quarantine_data = pd.read_parquet(
            quarantine_path,
            columns=metadata_columns + ["rejection_reason"],
        )

        if not quarantine_data["rejection_reason"].notna().all():
            return False

        combined = pd.concat(
            [valid_data, quarantine_data],
            ignore_index=True,
        )

        if len(combined) != expected_total_rows:
            return False

        expected_row_numbers = np.arange(
            2,
            expected_total_rows + 2,
        )

        actual_row_numbers = np.sort(
            combined["source_row_number"].to_numpy()
        )

        if not np.array_equal(
            actual_row_numbers,
            expected_row_numbers,
        ):
            return False

        if not combined["batch_id"].eq(expected_batch_id).all():
            return False

        if not combined["source_checksum"].eq(expected_checksum).all():
            return False

        return bool(
            combined["validation_input_checksum"].eq(
                expected_input_checksum
            ).all()
        )

    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Hasil validasi sebelumnya tidak dapat diverifikasi: %s",
            error,
        )

        return False


# ============================================================
# 10. PROSES UTAMA VALIDASI
# ============================================================

def run_validation(
    input_path: Path | str | None = None,
    validated_dir: Path | str = VALIDATED_DIR,
    quarantine_dir: Path | str = QUARANTINE_DIR,
) -> dict[str, Any]:
    """
    Menjalankan keseluruhan proses data validation.

    Tahapan:
    1. Menentukan file Bronze.
    2. Menghitung checksum file Bronze.
    3. Membaca Parquet.
    4. Memvalidasi skema dan metadata batch.
    5. Memeriksa idempotency.
    6. Memvalidasi setiap baris.
    7. Memisahkan data valid dan quarantine.
    8. Menyimpan kedua hasil dalam format Parquet.
    """

    logger.info("=== MEMULAI DATA VALIDATION ===")

    # --------------------------------------------------------
    # 10.1 Menentukan file input
    # --------------------------------------------------------

    if input_path is None:
        bronze_path = discover_bronze_file()
    else:
        bronze_path = Path(input_path).expanduser()

        if not bronze_path.is_absolute():
            bronze_path = PROJECT_ROOT / bronze_path

    validated_dir = Path(validated_dir).expanduser()
    quarantine_dir = Path(quarantine_dir).expanduser()

    if not validated_dir.is_absolute():
        validated_dir = PROJECT_ROOT / validated_dir

    if not quarantine_dir.is_absolute():
        quarantine_dir = PROJECT_ROOT / quarantine_dir

    if not bronze_path.is_file():
        raise FileNotFoundError(
            f"File Bronze tidak ditemukan: {bronze_path}"
        )

    # --------------------------------------------------------
    # 10.2 Menghitung checksum input Bronze
    # --------------------------------------------------------

    input_checksum = calculate_sha256(bronze_path)

    logger.info(
        "Checksum Bronze: %s",
        input_checksum,
    )

    # --------------------------------------------------------
    # 10.3 Membaca Bronze Parquet
    # --------------------------------------------------------

    dataframe = pd.read_parquet(bronze_path)

    if dataframe.empty:
        raise ValueError(
            "File Bronze tidak memiliki baris data."
        )

    logger.info(
        "Input Bronze: %s baris dan %s kolom.",
        len(dataframe),
        len(dataframe.columns),
    )

    # --------------------------------------------------------
    # 10.4 Memvalidasi skema dan metadata batch
    # --------------------------------------------------------

    metadata = validate_batch_metadata(dataframe)

    batch_id = metadata["batch_id"]
    source_checksum = metadata["source_checksum"]

    total_rows = len(dataframe)

    output_suffix = source_checksum[:16]

    valid_path = (
        validated_dir
        / f"driver_behavior_valid_{output_suffix}.parquet"
    )

    quarantine_path = (
        quarantine_dir
        / f"driver_behavior_quarantine_{output_suffix}.parquet"
    )

    # --------------------------------------------------------
    # 10.5 Memeriksa apakah validasi sudah pernah dilakukan
    # --------------------------------------------------------

    if outputs_already_valid(
        valid_path=valid_path,
        quarantine_path=quarantine_path,
        expected_checksum=source_checksum,
        expected_input_checksum=input_checksum,
        expected_batch_id=batch_id,
        expected_total_rows=total_rows,
    ):

        valid_count = len(
            pd.read_parquet(valid_path)
        )

        rejected_count = len(
            pd.read_parquet(quarantine_path)
        )

        logger.info(
            "Batch sudah berhasil divalidasi sebelumnya."
        )

        logger.info(
            "Tidak membuat ulang output validasi."
        )

        return {
            "status": "skipped",
            "batch_id": batch_id,
            "total_records": total_rows,
            "valid_records": valid_count,
            "rejected_records": rejected_count,
            "valid_path": str(valid_path),
            "quarantine_path": str(quarantine_path),
        }

    # --------------------------------------------------------
    # 10.6 Menambahkan checksum file Bronze
    # --------------------------------------------------------

    dataframe["validation_input_checksum"] = input_checksum

    # --------------------------------------------------------
    # 10.7 Menjalankan validasi setiap baris
    # --------------------------------------------------------

    valid_data, quarantine_data, summary = validate_dataframe(
        dataframe
    )

    # --------------------------------------------------------
    # 10.8 Menyimpan hasil validasi
    # --------------------------------------------------------

    save_parquet_atomic(
        valid_data,
        valid_path,
    )

    save_parquet_atomic(
        quarantine_data,
        quarantine_path,
    )

    logger.info("=== DATA VALIDATION SELESAI ===")

    return {
        "status": "created",
        "batch_id": batch_id,
        **summary,
        "valid_path": str(valid_path),
        "quarantine_path": str(quarantine_path),
    }


# ============================================================
# 11. EKSEKUSI MELALUI TERMINAL
# ============================================================

def main() -> int:
    """Menyediakan antarmuka eksekusi melalui terminal."""

    parser = argparse.ArgumentParser(
        description="Modul validasi Driver Telemetry Pipeline."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Lokasi file Bronze Parquet.",
    )

    parser.add_argument(
        "--validated-dir",
        type=Path,
        default=VALIDATED_DIR,
        help="Direktori penyimpanan data valid.",
    )

    parser.add_argument(
        "--quarantine-dir",
        type=Path,
        default=QUARANTINE_DIR,
        help="Direktori penyimpanan data tidak valid.",
    )

    args = parser.parse_args()

    try:
        result = run_validation(
            input_path=args.input,
            validated_dir=args.validated_dir,
            quarantine_dir=args.quarantine_dir,
        )

        print("\n=== HASIL DATA VALIDATION ===")

        print(f"Status          : {result['status']}")
        print(f"Batch ID        : {result['batch_id']}")
        print(f"Total Records   : {result['total_records']}")
        print(f"Valid Records   : {result['valid_records']}")
        print(f"Rejected Records: {result['rejected_records']}")

        print(f"\nValid Output    : {result['valid_path']}")
        print(f"Quarantine      : {result['quarantine_path']}")

        return 0

    except Exception:
        logger.exception("Data validation gagal.")

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
