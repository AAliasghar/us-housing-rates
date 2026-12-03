"""Shared test fixtures."""

import os

import psycopg
import pytest


@pytest.fixture
def db():
    """A connection to the local Postgres, inside a transaction that is always rolled back.

    Without Postgres, tests that use it are skipped on a developer machine, so the unit
    tests still run anywhere. In CI they fail instead: CI provides the database, so a
    missing one is a broken pipeline, not a reason to skip. Nothing a test writes is kept.
    """
    from pipeline.db import connect

    try:
        conn = connect(connect_timeout=3)
    except psycopg.OperationalError as error:
        if os.environ.get("CI"):
            pytest.fail(f"Postgres not reachable in CI: {error}")
        pytest.skip(f"Postgres not reachable: {error}")
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()
