"""
Modul Data Ingestion
--------------------
Membaca dataset CSV, menghitung checksum sumber,
menambahkan metadata teknis, dan menyimpan hasil
ke dalam format Parquet pada Bronze Layer.

Mendukung:
- SHA-256 source identification
- Deterministic batch_id
- Technical metadata enrichment
- Idempotent ingestion
- Atomic Parquet writing
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import os
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv

# ============================================================
# 1. KONFIGURASI PROYEK
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Memuat konfigurasi dari file .env
load_dotenv(PROJECT_ROOT / ".env")


def resolve_project_path(path_value: str) -> Path:
    """
    Mengubah path relatif menjadi path absolut
    berdasarkan direktori utama proyek.
    """

    path = Path(path_value).expanduser()

    if path.is_absolute():
        return path

    return PROJECT_ROOT / path


SOURCE_DIR = resolve_project_path(
    os.getenv("RAW_DATA_DIR", "data/raw")
)

BRONZE_DIR = resolve_project_path(
    os.getenv("BRONZE_DATA_DIR", "data/bronze")
)

DEFAULT_SOURCE_FILE = SOURCE_DIR / "Driver_Behavior.csv"


# ============================================================
# 2. LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# 3. SOURCE FILE CHECKSUM
# ============================================================

def calculate_sha256(
    file_path: Path,
    chunk_size: int = 1024 * 1024,
) -> str:
    """
    Menghitung SHA-256 file sumber secara bertahap.

    Pembacaan bertahap dilakukan agar file berukuran
    besar tidak perlu dimuat seluruhnya ke memori.
    """

    sha256_hash = hashlib.sha256()

    with file_path.open("rb") as file:
        while chunk := file.read(chunk_size):
            sha256_hash.update(chunk)

    return sha256_hash.hexdigest()


# ============================================================
# 4. BATCH IDENTIFICATION
# ============================================================

def generate_batch_id(source_checksum: str) -> str:
    """
    Menghasilkan batch_id deterministik berdasarkan
    SHA-256 file sumber.

    File sumber yang identik akan menghasilkan batch_id
    yang sama meskipun diproses pada waktu berbeda.
    """

    return f"sha256_{source_checksum}"


# ============================================================
# 5. SOURCE DATA READING
# ============================================================

def read_source_data(file_path: Path) -> pd.DataFrame:
    """
    Membaca dataset mentah menggunakan Pandas.
    """

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {file_path}"
        )

    if not file_path.is_file():
        raise ValueError(
            f"Path sumber bukan sebuah file: {file_path}"
        )

    logger.info("Membaca dataset: %s", file_path)

    dataframe = pd.read_csv(file_path)

    if dataframe.empty:
        raise ValueError(
            "Dataset tidak memiliki baris data."
        )

    logger.info(
        "Dataset berhasil dibaca: %s baris dan %s kolom.",
        len(dataframe),
        len(dataframe.columns),
    )

    return dataframe


# ============================================================
# 6. TECHNICAL METADATA ENRICHMENT
# ============================================================

def add_ingestion_metadata(
    dataframe: pd.DataFrame,
    source_file: str,
    batch_id: str,
    source_checksum: str,
) -> pd.DataFrame:
    """
    Menambahkan metadata teknis pada setiap baris data.

    Metadata:
    - ingestion_timestamp
    - batch_id
    - source_file
    - source_checksum
    """

    result = dataframe.copy()

    ingestion_timestamp = pd.Timestamp.now(tz="UTC")

    result["ingestion_timestamp"] = ingestion_timestamp
    result["batch_id"] = batch_id
    result["source_file"] = source_file
    result["source_checksum"] = source_checksum

    return result


# ============================================================
# 7. IDEMPOTENCY CHECK
# ============================================================

def is_existing_output_valid(
    output_path: Path,
    expected_batch_id: str,
    expected_checksum: str,
    expected_source_file: str,
    expected_row_count: int,
) -> bool:
    """
    Memeriksa apakah hasil Parquet dari batch yang sama
    sudah tersedia dan masih dapat dibaca.

    Jika hasil sesuai, ingestion dapat dilewati
    tanpa membuat duplikasi.
    """

    if not output_path.exists():
        return False

    try:
        metadata_columns = [
            "ingestion_timestamp",
            "batch_id",
            "source_file",
            "source_checksum",
        ]

        existing_data = pd.read_parquet(
            output_path,
            columns=metadata_columns,
        )

        if len(existing_data) != expected_row_count:
            return False

        checks = (
            existing_data["batch_id"].eq(expected_batch_id).all()
            and existing_data["source_checksum"].eq(
                expected_checksum
            ).all()
            and existing_data["source_file"].eq(
                expected_source_file
            ).all()
            and existing_data["ingestion_timestamp"].notna().all()
        )

        return bool(checks)

    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Hasil Parquet yang sudah ada tidak dapat diverifikasi: %s",
            error,
        )

        return False


# ============================================================
# 8. ATOMIC PARQUET STORAGE
# ============================================================

def save_to_parquet(
    dataframe: pd.DataFrame,
    output_path: Path,
) -> None:
    """
    Menyimpan DataFrame ke Parquet menggunakan
    file sementara sebelum mengganti file tujuan.

    os.replace digunakan agar file tujuan tidak
    ditimpa oleh hasil penulisan yang belum selesai.
    """

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = output_path.with_name(
        f".{output_path.stem}.{uuid.uuid4().hex}.tmp.parquet"
    )

    try:
        logger.info(
            "Menulis file sementara: %s",
            temporary_path.name,
        )

        dataframe.to_parquet(
            temporary_path,
            engine="pyarrow",
            index=False,
            compression="snappy",
        )

        # Mengganti file tujuan secara atomik
        os.replace(
            temporary_path,
            output_path,
        )

        logger.info(
            "Parquet berhasil disimpan: %s",
            output_path,
        )

    except Exception:
        if temporary_path.exists():
            temporary_path.unlink()

        raise


# ============================================================
# 9. MAIN INGESTION PROCESS
# ============================================================

def run_ingestion(
    source_path: Path | str = DEFAULT_SOURCE_FILE,
    output_dir: Path | str = BRONZE_DIR,
) -> dict[str, Any]:
    """
    Menjalankan keseluruhan proses ingestion.

    Tahapan:
    1. Memeriksa file sumber.
    2. Menghitung checksum.
    3. Membaca dataset.
    4. Memastikan sumber tidak berubah saat dibaca.
    5. Membentuk batch_id.
    6. Memeriksa hasil ingestion sebelumnya.
    7. Menambahkan metadata teknis.
    8. Menyimpan hasil ke Parquet.
    """

    source_path = Path(source_path).expanduser()
    output_dir = Path(output_dir).expanduser()

    if not source_path.is_absolute():
        source_path = PROJECT_ROOT / source_path

    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    logger.info("=== MEMULAI DATA INGESTION ===")

    # Tahap 1: Memastikan file sumber tersedia
    if not source_path.is_file():
        raise FileNotFoundError(
            f"File sumber tidak ditemukan: {source_path}"
        )

    source_file = source_path.name

    # Tahap 2: Menghitung checksum sebelum membaca data
    checksum_before = calculate_sha256(source_path)

    logger.info(
        "SHA-256 sumber: %s",
        checksum_before,
    )

    # Tahap 3: Membaca dataset
    dataframe = read_source_data(source_path)

    # Tahap 4: Memastikan file sumber tidak berubah
    # selama proses pembacaan berlangsung
    checksum_after = calculate_sha256(source_path)

    if checksum_before != checksum_after:
        raise RuntimeError(
            "File sumber berubah selama proses ingestion."
        )

    source_checksum = checksum_after

    # Tahap 5: Membentuk batch_id deterministik
    batch_id = generate_batch_id(source_checksum)

    logger.info("Batch ID: %s", batch_id)

    # Nama output dibentuk berdasarkan identitas sumber
    output_filename = (
        f"driver_behavior_{source_checksum[:16]}.parquet"
    )

    output_path = output_dir / output_filename

    # Tahap 6: Memeriksa apakah batch sudah diproses
    if is_existing_output_valid(
        output_path=output_path,
        expected_batch_id=batch_id,
        expected_checksum=source_checksum,
        expected_source_file=source_file,
        expected_row_count=len(dataframe),
    ):

        logger.info(
            "Batch sudah berhasil di-ingest sebelumnya."
        )

        logger.info(
            "Tidak membuat duplikasi Parquet."
        )

        return {
            "status": "skipped",
            "batch_id": batch_id,
            "source_file": source_file,
            "source_checksum": source_checksum,
            "row_count": len(dataframe),
            "output_path": str(output_path),
        }

    # Tahap 7: Menambahkan metadata teknis
    dataframe_with_metadata = add_ingestion_metadata(
        dataframe=dataframe,
        source_file=source_file,
        batch_id=batch_id,
        source_checksum=source_checksum,
    )

    # Tahap 8: Menyimpan ke Bronze Layer
    save_to_parquet(
        dataframe=dataframe_with_metadata,
        output_path=output_path,
    )

    logger.info("=== DATA INGESTION BERHASIL ===")

    return {
        "status": "created",
        "batch_id": batch_id,
        "source_file": source_file,
        "source_checksum": source_checksum,
        "row_count": len(dataframe_with_metadata),
        "output_path": str(output_path),
    }


# ============================================================
# 10. COMMAND LINE EXECUTION
# ============================================================

def main() -> int:
    """
    Menyediakan antarmuka eksekusi melalui terminal.
    """

    parser = argparse.ArgumentParser(
        description="Modul ingestion Driver Telemetry Pipeline."
    )

    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE_FILE,
        help="Lokasi file CSV sumber.",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=BRONZE_DIR,
        help="Direktori penyimpanan Bronze Parquet.",
    )

    args = parser.parse_args()

    try:
        result = run_ingestion(
            source_path=args.source,
            output_dir=args.output_dir,
        )

        print("\n=== HASIL DATA INGESTION ===")
        print(f"Status          : {result['status']}")
        print(f"Batch ID        : {result['batch_id']}")
        print(f"Source File     : {result['source_file']}")
        print(f"SHA-256         : {result['source_checksum']}")
        print(f"Jumlah Baris    : {result['row_count']}")
        print(f"Output Parquet  : {result['output_path']}")

        return 0

    except Exception:
        logger.exception("Data ingestion gagal.")

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
