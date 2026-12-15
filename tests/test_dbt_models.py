"""Integration tests for the dbt project: a real dbt build against a real Postgres.

dbt runs in its own connection, so it cannot see rows inside a test's open transaction.
These tests therefore commit a small known data set into two throwaway schemas, build into
them, and drop both schemas at the end. The real raw and analytics schemas are never touched.
"""

import os
import uuid
from datetime import date

import pandas as pd
import psycopg
import pytest

from pipeline.db import connect, create_tables
from pipeline.dbt_runner import dbt_args, run_dbt
from pipeline.transform import join_series, to_monthly

pytestmark = pytest.mark.integration

HOUSE_PRICES = [
    (date(2024, 1, 1), 400.0),
    (date(2024, 2, 1), 402.5),
    (date(2024, 3, 1), 405.1),
    (date(2024, 4, 1), 407.9),
]

# Weekly, with one blank week in February.
MORTGAGE_RATE = [
    (date(2024, 1, 4), 6.62), (date(2024, 1, 11), 6.66), (date(2024, 1, 18), 6.60), (date(2024, 1, 25), 6.69),
    (date(2024, 2, 1), 6.63), (date(2024, 2, 8), None), (date(2024, 2, 15), 6.77), (date(2024, 2, 22), 6.90),
    (date(2024, 3, 7), 6.88), (date(2024, 3, 21), 6.87), (date(2024, 3, 28), 6.79),
    (date(2024, 4, 4), 6.82), (date(2024, 4, 11), 6.88), (date(2024, 4, 18), 7.10), (date(2024, 4, 25), 7.17),
]

# Rows that break a rule in seeds/series_rules.csv, and the rule each one breaks.
BAD_ROWS = [
    ("MORTGAGE30US", date(2024, 3, 14), 31.0, "above max_value"),
    ("HPIPONM226S", date(2024, 5, 1), -5.0, "below min_value"),
    ("UNRATE", date(2024, 1, 1), 3.7, "no rule for this series"),
]


def _open_connection() -> psycopg.Connection:
    try:
        return connect(connect_timeout=3, autocommit=True)
    except psycopg.OperationalError as error:
        if os.environ.get("CI"):
            pytest.fail(f"Postgres not reachable in CI: {error}")
        pytest.skip(f"Postgres not reachable: {error}")


@pytest.fixture(scope="module")
def built():
    """Load the data set into throwaway schemas, run dbt build, and yield (conn, schema)."""
    conn = _open_connection()
    suffix = uuid.uuid4().hex[:8]
    raw_schema, schema = f"test_raw_{suffix}", f"test_analytics_{suffix}"
    try:
        create_tables(conn)
        conn.execute(f"CREATE SCHEMA {raw_schema}")
        conn.execute(f"CREATE TABLE {raw_schema}.fred_observations (LIKE raw.fred_observations INCLUDING ALL)")
        rows = (
            [("HPIPONM226S", day, value) for day, value in HOUSE_PRICES]
            + [("MORTGAGE30US", day, value) for day, value in MORTGAGE_RATE]
            + [(series_id, day, value) for series_id, day, value, _ in BAD_ROWS]
        )
        with conn.cursor() as cursor:
            cursor.executemany(
                f"INSERT INTO {raw_schema}.fred_observations (series_id, date, value) VALUES (%s, %s, %s)", rows
            )

        with pytest.MonkeyPatch.context() as env:
            env.setenv("DBT_RAW_SCHEMA", raw_schema)
            env.setenv("DBT_SCHEMA", schema)
            run_dbt(dbt_args("build"))
        yield conn, schema
    finally:
        conn.execute(f"DROP SCHEMA IF EXISTS {raw_schema} CASCADE")
        conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        conn.close()


def _query(conn: psycopg.Connection, sql: str) -> list[tuple]:
    return conn.execute(sql).fetchall()


def _as_table(rows) -> pd.DataFrame:
    return pd.DataFrame(
        {"date": pd.to_datetime([day for day, _ in rows]), "value": [float("nan") if v is None else v for _, v in rows]}
    )


def test_joined_monthly_matches_the_python_pipeline(built):
    conn, schema = built
    rows = _query(conn, f"SELECT date, house_prices, mortgage_rate FROM {schema}.joined_monthly ORDER BY date")
    actual = pd.DataFrame(rows, columns=["date", "house_prices", "mortgage_rate"])
    actual["date"] = pd.to_datetime(actual["date"])
    actual[["house_prices", "mortgage_rate"]] = actual[["house_prices", "mortgage_rate"]].astype(float)

    # Python never sees the quarantined rows, because dbt excludes them before averaging.
    expected = join_series(
        {"house_prices": _as_table(HOUSE_PRICES), "mortgage_rate": to_monthly(_as_table(MORTGAGE_RATE))}
    )
    pd.testing.assert_frame_equal(actual, expected, check_dtype=False)


def test_blank_week_is_skipped_not_quarantined(built):
    conn, schema = built
    [(value, observations)] = _query(
        conn,
        f"SELECT value, observations FROM {schema}.int_observations_monthly "
        f"WHERE series_id = 'MORTGAGE30US' AND date = '2024-02-01'",
    )
    assert observations == 3
    assert float(value) == pytest.approx((6.63 + 6.77 + 6.90) / 3)


def test_every_bad_row_is_quarantined_with_its_rule(built):
    conn, schema = built
    rows = _query(conn, f"SELECT series_id, date, value, failed_rule FROM {schema}.quarantine_fred_observations")
    assert sorted((s, d, float(v), r) for s, d, v, r in rows) == sorted(BAD_ROWS)


def test_rate_above_the_maximum_does_not_reach_the_monthly_average(built):
    conn, schema = built
    [(value, observations)] = _query(
        conn,
        f"SELECT value, observations FROM {schema}.int_observations_monthly "
        f"WHERE series_id = 'MORTGAGE30US' AND date = '2024-03-01'",
    )
    assert observations == 3
    assert float(value) == pytest.approx((6.88 + 6.87 + 6.79) / 3)


def test_series_without_a_rule_never_reaches_the_monthly_table(built):
    conn, schema = built
    assert _query(conn, f"SELECT * FROM {schema}.int_observations_monthly WHERE series_id = 'UNRATE'") == []
