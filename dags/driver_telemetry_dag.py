from __future__ import annotations

import logging
import sys
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG

# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# 2. IMPORT PIPELINE MODULES
# ============================================================

from src.ingestion.ingest import (
    BRONZE_DIR,
    DEFAULT_SOURCE_FILE,
    run_ingestion,
)
from src.loading.load_warehouse import (
    DUCKDB_PATH,
    load_to_warehouse,
)
from src.transformation.transform import (
    SILVER_DIR,
    run_transformation,
)
from src.validation.validate import (
    QUARANTINE_DIR,
    VALIDATED_DIR,
    run_validation,
)

# ============================================================
# 3. LOGGING CONFIGURATION
# ============================================================

logger = logging.getLogger("driver_telemetry_dag")


# ============================================================
# 4. FAILURE CALLBACK
# ============================================================

def task_failure_callback(context: dict) -> None:
    """
    Mencatat informasi ketika sebuah task gagal.
    """

    task_instance = context.get("ti")
    exception = context.get("exception")

    dag_id = (
        task_instance.dag_id
        if task_instance
        else "unknown"
    )

    task_id = (
        task_instance.task_id
        if task_instance
        else "unknown"
    )

    run_id = context.get("run_id", "unknown")

    logger.error(
        "AIRFLOW TASK FAILURE | "
        "DAG: %s | TASK: %s | RUN: %s | ERROR: %s",
        dag_id,
        task_id,
        run_id,
        exception,
    )


# ============================================================
# 5. HELPER: GET UPSTREAM OUTPUT
# ============================================================

def get_upstream_output(
    ti,
    task_id: str,
    output_key: str,
) -> Path:
    """
    Mengambil lokasi output dari task sebelumnya
    melalui XCom.
    """

    result = ti.xcom_pull(task_ids=task_id)

    if not isinstance(result, dict):
        raise TypeError(
            f"Output dari task {task_id} harus berupa dictionary."
        )

    output_path = result.get(output_key)

    if not output_path:
        raise ValueError(
            f"Key {output_key} tidak ditemukan "
            f"dalam output task {task_id}."
        )

    path = Path(output_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"File output tidak ditemukan: {path}"
        )

    return path


# ============================================================
# 6. TASK: INGESTION
# ============================================================

def ingestion_task() -> dict:

    logger.info("AIRFLOW: MEMULAI INGESTION")


    result = run_ingestion(
        source_path=DEFAULT_SOURCE_FILE,
        output_dir=BRONZE_DIR,
    )

    logger.info(
        "AIRFLOW: INGESTION SELESAI | STATUS: %s",
        result["status"],
    )

    return result

# ============================================================
# 7. TASK: VALIDATION
# ============================================================

def validation_task(ti) -> dict:

    logger.info("AIRFLOW: MEMULAI VALIDATION")

    bronze_path = get_upstream_output(
        ti=ti,
        task_id="ingestion",
        output_key="output_path",
    )

    result = run_validation(
        input_path=bronze_path,
        validated_dir=VALIDATED_DIR,
        quarantine_dir=QUARANTINE_DIR,
    )

    logger.info(
        "AIRFLOW: VALIDATION SELESAI | STATUS: %s",
        result["status"],
    )

    return result


# ============================================================
# 8. TASK: TRANSFORMATION
# ============================================================

def transformation_task(ti) -> dict:

    logger.info("AIRFLOW: MEMULAI TRANSFORMATION")

    validated_path = get_upstream_output(
        ti=ti,
        task_id="validation",
        output_key="valid_path",
    )

    result = run_transformation(
        input_path=validated_path,
        output_dir=SILVER_DIR,
    )

    logger.info(
        "AIRFLOW: TRANSFORMATION SELESAI | STATUS: %s",
        result["status"],
    )

    return result


# ============================================================
# 9. TASK: LOADING
# ============================================================

def loading_task(ti) -> dict:

    logger.info("AIRFLOW: MEMULAI LOADING")

    silver_path = get_upstream_output(
        ti=ti,
        task_id="transformation",
        output_key="output_path",
    )

    result = load_to_warehouse(
        source_path=silver_path,
        database_path=DUCKDB_PATH,
    )

    logger.info(
        "AIRFLOW: LOADING SELESAI | ROW COUNT: %s",
        result["row_count"],
    )

    return result


# ============================================================
# 10. DAG DEFINITION
# ============================================================

local_timezone = pendulum.timezone("Asia/Jakarta")

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
    "on_retry_callback": task_failure_callback,
    "on_failure_callback": task_failure_callback,
}


with DAG(
    dag_id="driver_telemetry_pipeline",
    description=(
        "Automated vehicle telemetry data processing "
        "pipeline using Airflow and DuckDB."
    ),
    default_args=default_args,
    start_date=pendulum.datetime(
        2026,
        12,
        12,
        tz=local_timezone,
    ),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    tags=[
        "vehicle-telemetry",
        "data-pipeline",
        "duckdb",
    ],
) as dag:

    ingestion = PythonOperator(
        task_id="ingestion",
        python_callable=ingestion_task,
        show_return_value_in_logs=False,
    )

    validation = PythonOperator(
        task_id="validation",
        python_callable=validation_task,
        show_return_value_in_logs=False,
    )

    transformation = PythonOperator(
        task_id="transformation",
        python_callable=transformation_task,
        show_return_value_in_logs=False,
    )

    loading = PythonOperator(
        task_id="loading",
        python_callable=loading_task,
        show_return_value_in_logs=False,
    )

    # Task dependencies
    ingestion >> validation >> transformation >> loading
