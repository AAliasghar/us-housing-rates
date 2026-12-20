"""When and how Airflow runs the pipeline: schedule, retries and the task commands.

Kept free of Airflow imports, so these settings are tested anywhere, and the DAG file in
orchestration/dags/ only wires them together.
"""

from datetime import timedelta

# Fridays at 06:00 New York time. FRED publishes the weekly mortgage rate on Thursday
# afternoon, so Friday morning picks it up the next working day.
SCHEDULE = "0 6 * * 5"
TIMEZONE = "America/New_York"

# Retry settings for every task. A download from FRED can fail for a moment (a timeout,
# a 503), so each task gets a second and a third try before the run is marked failed.
# TODO(step 15, yours): a dict with three keys:
#   "owner"       -> "housing"
#   "retries"     -> 2
#   "retry_delay" -> timedelta(minutes=5)
DEFAULT_ARGS: dict = {}

# The Airflow image has two Pythons: Airflow's own, with the pipeline libraries, and a
# separate environment for dbt, whose dependencies clash with Airflow's.
PIPELINE_PYTHON = "python"
DBT_PYTHON = "/opt/dbt-venv/bin/python"


def load_command(full_refresh: bool = False) -> str:
    """Return the shell command of the load task: the same command a person would type."""
    command = f"{PIPELINE_PYTHON} -m pipeline.load"
    if full_refresh:
        command += " --full-refresh"
    return command


def dbt_command() -> str:
    """Return the shell command of the dbt task: build every model and run every test."""
    return f"{DBT_PYTHON} -m pipeline.dbt_runner build"
