"""Tests for pipeline.schedule: the Airflow settings, checked without Airflow."""

from datetime import timedelta

from pipeline.schedule import DEFAULT_ARGS, SCHEDULE, TIMEZONE, dbt_command, load_command


def test_tasks_belong_to_the_housing_pipeline():
    assert DEFAULT_ARGS["owner"] == "housing"


def test_each_task_is_retried_twice():
    assert DEFAULT_ARGS["retries"] == 2


def test_retries_wait_five_minutes():
    assert DEFAULT_ARGS["retry_delay"] == timedelta(minutes=5)


def test_runs_on_friday_morning_new_york_time():
    minute, hour, day_of_month, month, day_of_week = SCHEDULE.split()
    assert (minute, hour, day_of_month, month, day_of_week) == ("0", "6", "*", "*", "5")
    assert TIMEZONE == "America/New_York"


def test_load_command_is_the_normal_load():
    assert load_command() == "python -m pipeline.load"


def test_load_command_can_reload_every_date():
    assert load_command(full_refresh=True) == "python -m pipeline.load --full-refresh"


def test_dbt_runs_in_its_own_environment():
    assert dbt_command() == "/opt/dbt-venv/bin/python -m pipeline.dbt_runner build"
