import pandas as pd

from src.validation.validate import validate_dataframe


def valid_record():
    checksum = "a" * 64

    return {
        "speed_kmph": 60.0,
        "accel_x": 1.2,
        "accel_y": 0.5,
        "brake_pressure": 30.0,
        "steering_angle": 10.0,
        "throttle": 50.0,
        "lane_deviation": 0.2,
        "phone_usage": 0,
        "headway_distance": 20.0,
        "reaction_time": 1.0,
        "behavior_label": "Safe",
        "ingestion_timestamp": "2026-12-12T10:00:00Z",
        "batch_id": f"sha256_{checksum}",
        "source_file": "Driver_Behavior.csv",
        "source_checksum": checksum,
    }


def test_valid_record_is_accepted():
    dataframe = pd.DataFrame([valid_record()])

    valid, quarantine, summary = validate_dataframe(dataframe)

    assert len(valid) == 1
    assert len(quarantine) == 0
    assert summary["valid_records"] == 1
    assert summary["rejected_records"] == 0


def test_invalid_records_are_quarantined():
    records = []

    invalid_phone = valid_record()
    invalid_phone["phone_usage"] = 2
    records.append(invalid_phone)

    invalid_reaction = valid_record()
    invalid_reaction["reaction_time"] = 0
    records.append(invalid_reaction)

    invalid_label = valid_record()
    invalid_label["behavior_label"] = "Unknown"
    records.append(invalid_label)

    dataframe = pd.DataFrame(records)

    valid, quarantine, summary = validate_dataframe(dataframe)

    assert len(valid) == 0
    assert len(quarantine) == 3
    assert summary["rejected_records"] == 3

    reasons = quarantine["rejection_reason"].tolist()

    assert "invalid_binary_value:phone_usage" in reasons[0]
    assert "invalid_reaction_time" in reasons[1]
    assert "invalid_category:behavior_label" in reasons[2]


def test_duplicate_records_are_detected():
    record = valid_record()
    dataframe = pd.DataFrame([record, record])

    valid, quarantine, summary = validate_dataframe(dataframe)

    assert len(valid) == 1
    assert len(quarantine) == 1
    assert summary["duplicate_records"] == 1
    assert quarantine.iloc[0]["rejection_reason"] == "duplicate_record"
