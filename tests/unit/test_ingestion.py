import hashlib

from src.ingestion.ingest import (
    calculate_sha256,
    generate_batch_id,
)


def test_calculate_sha256(tmp_path):
    file_path = tmp_path / "sample.txt"
    content = b"driver telemetry pipeline"
    file_path.write_bytes(content)

    expected_checksum = hashlib.sha256(content).hexdigest()

    result = calculate_sha256(file_path, chunk_size=4)

    assert result == expected_checksum


def test_generate_batch_id():
    checksum = "abc123"

    result = generate_batch_id(checksum)

    assert result == "sha256_abc123"


def test_generate_batch_id_is_deterministic():
    checksum = "abc123"

    first_result = generate_batch_id(checksum)
    second_result = generate_batch_id(checksum)

    assert first_result == second_result
