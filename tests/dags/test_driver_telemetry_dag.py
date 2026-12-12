from datetime import timedelta

from dags.driver_telemetry_dag import dag


def test_dag_id():
    assert dag.dag_id == "driver_telemetry_pipeline"


def test_dag_has_four_expected_tasks():
    expected_tasks = {
        "ingestion",
        "validation",
        "transformation",
        "loading",
    }

    assert set(dag.task_ids) == expected_tasks


def test_task_dependencies():
    assert dag.get_task("ingestion").downstream_task_ids == {
        "validation"
    }

    assert dag.get_task("validation").downstream_task_ids == {
        "transformation"
    }

    assert dag.get_task("transformation").downstream_task_ids == {
        "loading"
    }

    assert dag.get_task("loading").downstream_task_ids == set()


def test_task_retry_configuration():
    for task_id in dag.task_ids:
        task = dag.get_task(task_id)

        assert task.retries == 1
        assert task.retry_delay == timedelta(minutes=5)
        assert task.on_failure_callback is not None
        assert task.on_retry_callback is not None


def test_dag_run_configuration():
    assert dag.catchup is False
    assert dag.max_active_runs == 1
