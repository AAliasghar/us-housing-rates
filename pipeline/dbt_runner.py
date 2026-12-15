"""Run the dbt project in dbt/ from Python, for the tests and later for Airflow.

Run it from the project folder, with Postgres running:

    python -m pipeline.dbt_runner build                           # every model and test
    python -m pipeline.dbt_runner build --select joined_monthly   # one model and its tests
"""

import argparse
from pathlib import Path

from dbt.cli.main import dbtRunner, dbtRunnerResult

# Absolute, so dbt finds the project and profiles.yml from any working directory.
DBT_DIR = str(Path(__file__).resolve().parent.parent / "dbt")


class DbtFailed(RuntimeError):
    """A dbt command finished with an error or a failing test."""


def dbt_args(command: str, select: str | None = None, full_refresh: bool = False) -> list[str]:
    """Return the dbt arguments for `command`, pointed at this repo's project and profile.

        dbt_args("build")
        -> ["build", "--project-dir", DBT_DIR, "--profiles-dir", DBT_DIR]

    `select` adds "--select" and the selection; `full_refresh` adds "--full-refresh";
    when both are given, the selection comes first.
    """
    args = [command, "--project-dir", DBT_DIR, "--profiles-dir", DBT_DIR]
    if select:
        args += ["--select", select]
    if full_refresh:
        args.append("--full-refresh")
    return args


def run_dbt(args: list[str]) -> dbtRunnerResult:
    """Run dbt in this process and return its result; raise DbtFailed when it fails.

    dbt reports failure in the result instead of raising, so a caller that forgot to check
    would carry on after a failed test. Raising makes the failure impossible to miss.
    """
    result = dbtRunner().invoke(args)
    if not result.success:
        raise DbtFailed("dbt " + " ".join(args) + " failed") from result.exception
    return result


def parse_args(argv=None) -> argparse.Namespace:
    """Read the command-line options; `argv` is replaceable for tests."""
    parser = argparse.ArgumentParser(description="Run the dbt project.")
    parser.add_argument("command", choices=["build", "run", "test", "seed"], help="the dbt command")
    parser.add_argument("--select", help="run only these models, in dbt's selection syntax")
    parser.add_argument("--full-refresh", action="store_true", help="rebuild incremental models from scratch")
    return parser.parse_args(argv)


def main(argv=None) -> None:
    options = parse_args(argv)
    run_dbt(dbt_args(options.command, select=options.select, full_refresh=options.full_refresh))


if __name__ == "__main__":
    main()
