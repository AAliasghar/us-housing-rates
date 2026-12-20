"""Create Airflow's own database next to the project's data, if it does not exist yet.

Postgres runs its init scripts only when its volume is empty, so a volume created before
Airflow was added would never get this database. This runs before every `airflow db
migrate` instead, and does nothing once the database exists.

Connection settings come from the standard PG* environment variables.
"""

import os

import psycopg
from psycopg import sql

NAME = os.environ.get("AIRFLOW_METADATA_DB", "airflow")


def main() -> None:
    # CREATE DATABASE cannot run inside a transaction, hence autocommit.
    with psycopg.connect(autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (NAME,)).fetchone()
        if exists:
            print(f"Database {NAME} already exists.")
            return
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(NAME)))
        print(f"Created database {NAME}.")


if __name__ == "__main__":
    main()
