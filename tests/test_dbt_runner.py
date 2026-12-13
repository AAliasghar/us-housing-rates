"""Tests for pipeline.dbt_runner. No database needed: they only check the arguments."""

from pathlib import Path

import pytest

from pipeline.dbt_runner import DBT_DIR, dbt_args, parse_args

PROJECT = ["--project-dir", DBT_DIR, "--profiles-dir", DBT_DIR]


def test_dbt_dir_holds_the_project_and_profile():
    assert (Path(DBT_DIR) / "dbt_project.yml").is_file()
    assert (Path(DBT_DIR) / "profiles.yml").is_file()


def test_command_comes_first_then_the_project():
    assert dbt_args("build") == ["build"] + PROJECT


def test_other_commands_work_the_same_way():
    assert dbt_args("test") == ["test"] + PROJECT


def test_select_adds_the_selection():
    assert dbt_args("build", select="joined_monthly") == ["build"] + PROJECT + ["--select", "joined_monthly"]


def test_full_refresh_adds_the_flag():
    assert dbt_args("run", full_refresh=True) == ["run"] + PROJECT + ["--full-refresh"]


def test_selection_comes_before_full_refresh():
    expected = ["build"] + PROJECT + ["--select", "joined_monthly", "--full-refresh"]
    assert dbt_args("build", select="joined_monthly", full_refresh=True) == expected


def test_each_call_returns_a_new_list():
    # A list shared between calls would keep "--select" from an earlier call.
    dbt_args("build", select="joined_monthly")
    assert dbt_args("build") == ["build"] + PROJECT


def test_parse_args_reads_the_options():
    options = parse_args(["build", "--select", "joined_monthly", "--full-refresh"])
    assert (options.command, options.select, options.full_refresh) == ("build", "joined_monthly", True)


def test_parse_args_rejects_an_unknown_command():
    with pytest.raises(SystemExit):
        parse_args(["drop"])
