"""Weekly refresh: load new FRED values into Postgres, then rebuild and test the dbt models.

Trigger it by hand with {"full_refresh": true} to download every date again.
"""

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

from pipeline.schedule import DEFAULT_ARGS, SCHEDULE, TIMEZONE, dbt_command, load_command

with DAG(
    dag_id="housing_weekly",
    description="FRED -> raw.fred_observations -> dbt build",
    schedule=SCHEDULE,
    start_date=pendulum.datetime(2026, 12, 1, tz=TIMEZONE),
    # The loader finds its own starting point (the watermark), so missed weeks need no backfill.
    catchup=False,
    # Two runs at once would upsert the same rows in parallel.
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    params={"full_refresh": Param(False, type="boolean", description="Download every date again")},
    tags=["fred", "dbt"],
    doc_md=__doc__,
) as dag:
    load_raw = BashOperator(
        task_id="load_raw",
        bash_command=(
            "{% if params.full_refresh %}" + load_command(full_refresh=True)
            + "{% else %}" + load_command() + "{% endif %}"
        ),
    )

    # dbt reads only what load_raw committed, so it must wait for it to finish.
    dbt_build = BashOperator(task_id="dbt_build", bash_command=dbt_command())

    load_raw >> dbt_build
