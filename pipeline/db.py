"""Connection to the project's Postgres and creation of its tables."""

import os
from pathlib import Path

import psycopg

SQL_FOLDER = Path(__file__).resolve().parent.parent / "sql"
SCHEMA_FILES = [SQL_FOLDER / "raw_fred_observations.sql", SQL_FOLDER / "raw_metro.sql"]

# Local defaults match docker-compose.yml. Any standard PG* variable that is set overrides them,
# so CI and Airflow can point the same code at another database without code changes.
DEFAULTS = {"PGHOST": "localhost", "PGPORT": "5433", "PGUSER": "housing", "PGPASSWORD": "housing", "PGDATABASE": "housing"}


def connect(**options) -> psycopg.Connection:
    """Open a connection using the PG* variables, falling back to the local defaults."""
    settings = {name: os.environ.get(name, default) for name, default in DEFAULTS.items()}
    return psycopg.connect(
        host=settings["PGHOST"],
        port=settings["PGPORT"],
        user=settings["PGUSER"],
        password=settings["PGPASSWORD"],
        dbname=settings["PGDATABASE"],
        **options,
    )


def create_tables(conn: psycopg.Connection) -> None:
    """Create the raw schema and tables if they do not exist yet. Safe to run every time."""
    for schema_file in SCHEMA_FILES:
        conn.execute(schema_file.read_text(encoding="utf-8"))
