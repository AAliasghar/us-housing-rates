"""Tests for the Airflow DAG. They need Airflow, so they run inside the Airflow image:

    docker compose --profile airflow run --rm airflow-scheduler \
        bash -c "cd /opt/airflow/project && python -m pytest tests/test_dag.py"

Elsewhere they are skipped; tests/test_schedule.py checks the settings without Airflow.
The CI job that runs them inside the image sets REQUIRE_AIRFLOW=1, so there a missing
Airflow fails instead of skipping, and a green check really means the DAG was tested.
"""

import importlib.util
import os
from datetime import timedelta
from pathlib import Path

import pytest

if os.environ.get("REQUIRE_AIRFLOW"):
    import airflow.sdk  # noqa: F401
else:
    pytest.importorskip("airflow.sdk", reason="needs Apache Airflow; run inside the Airflow image")

DAG_FILE = Path(__file__).resolve().parent.parent / "orchestration" / "dags" / "housing_weekly.py"


@pytest.fixture(scope="module")
def dag():
    """Import the DAG file the way Airflow would: any error in it fails here."""
    spec = importlib.util.spec_from_file_location("housing_weekly", DAG_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.dag


def test_dag_has_the_expected_id_and_tasks(dag):
    assert dag.dag_id == "housing_weekly"
    assert sorted(dag.task_ids) == ["dbt_build", "load_raw"]


def test_dbt_runs_only_after_the_load(dag):
    assert dag.get_task("dbt_build").upstream_task_ids == {"load_raw"}
    assert dag.get_task("load_raw").upstream_task_ids == set()


def test_runs_weekly_without_catching_up_or_overlapping(dag):
    assert dag.catchup is False
    assert dag.max_active_runs == 1
    assert str(dag.timezone.name) == "America/New_York"


def test_every_task_retries_twice_after_five_minutes(dag):
    for task in dag.tasks:
        assert task.retries == 2
        assert task.retry_delay == timedelta(minutes=5)


def test_full_refresh_is_off_unless_asked(dag):
    assert dag.params["full_refresh"] is False
    command = dag.get_task("load_raw").bash_command
    assert "python -m pipeline.load --full-refresh" in command
    assert "{% if params.full_refresh %}" in command
