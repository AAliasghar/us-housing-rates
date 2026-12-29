"""Tests for pipeline.export_rate: the rate where the slider of the page starts."""

import json
from datetime import date

import pytest

from pipeline.dbt_runner import dbt_args, run_dbt
from pipeline.export_rate import read_rate, write_rate


RATES = [
    ("MORTGAGE30US", date(2026, 11, 25), 6.0),
    ("MORTGAGE30US", date(2026, 12, 3), 7.0),
    ("MORTGAGE30US", date(2026, 12, 10), 7.5),
    ("MORTGAGE30US", date(2027, 1, 7), None),
    ("HPIPONM226S", date(2027, 1, 1), 400.0),
]


@pytest.mark.integration
def test_the_newest_month_with_a_rate_is_used(throwaway_schemas):
    conn, raw_schema, schema = throwaway_schemas
    with conn.cursor() as cursor:
        cursor.executemany(
            f"INSERT INTO {raw_schema}.fred_observations (series_id, date, value) VALUES (%s, %s, %s)", RATES
        )
    run_dbt(dbt_args("build", select="+int_observations_monthly"))

    assert read_rate(conn, schema) == {"rate": 7.25, "year": 2026, "month": 12, "weeks": 2}

    conn.execute(f"DELETE FROM {raw_schema}.fred_observations")
    with pytest.raises(ValueError, match="no mortgage rate"):
        read_rate(conn, schema)


def test_the_file_goes_only_into_folders_that_exist(tmp_path):
    rate = {"rate": 7.2, "year": 2026, "month": 12, "weeks": 4}

    targets = write_rate(rate, [tmp_path, tmp_path / "no-page-yet"])

    assert targets == [tmp_path / "rate.json"]
    assert json.loads(targets[0].read_text(encoding="utf-8")) == rate
