"""Shared test fixtures."""

import os
import uuid

import psycopg
import pytest

RAW_TABLES = ["fred_observations", "fhfa_metro_prices", "acs_metro_estimates", "acs_district_estimates"]


def open_connection(**options) -> psycopg.Connection:
    """Connect to the local Postgres, or skip the test (in CI: fail it)."""
    from pipeline.db import connect

    try:
        return connect(connect_timeout=3, **options)
    except psycopg.OperationalError as error:
        if os.environ.get("CI"):
            pytest.fail(f"Postgres not reachable in CI: {error}")
        pytest.skip(f"Postgres not reachable: {error}")


@pytest.fixture
def db():
    """A connection to the local Postgres, inside a transaction that is always rolled back.

    Without Postgres, tests that use it are skipped on a developer machine, so the unit
    tests still run anywhere. In CI they fail instead: CI provides the database, so a
    missing one is a broken pipeline, not a reason to skip. Nothing a test writes is kept.
    """
    conn = open_connection()
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


@pytest.fixture(scope="module")
def throwaway_schemas():
    """Yield (conn, raw_schema, schema): empty copies of the raw tables, and a place to build into.

    dbt runs in its own connection, so it cannot see rows inside a test's open transaction.
    Its tests therefore commit into these two schemas, which are dropped at the end. The real
    raw and analytics schemas are never touched.
    """
    from pipeline.db import create_tables

    conn = open_connection(autocommit=True)
    suffix = uuid.uuid4().hex[:8]
    raw_schema, schema = f"test_raw_{suffix}", f"test_analytics_{suffix}"
    try:
        create_tables(conn)
        conn.execute(f"CREATE SCHEMA {raw_schema}")
        for table in RAW_TABLES:
            conn.execute(f"CREATE TABLE {raw_schema}.{table} (LIKE raw.{table} INCLUDING ALL)")
        with pytest.MonkeyPatch.context() as env:
            env.setenv("DBT_RAW_SCHEMA", raw_schema)
            env.setenv("DBT_SCHEMA", schema)
            yield conn, raw_schema, schema
    finally:
        conn.execute(f"DROP SCHEMA IF EXISTS {raw_schema} CASCADE")
        conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        conn.close()
