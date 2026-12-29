"""Load house prices, home values, incomes and rents per metro area and district into Postgres.

Run it from the project folder, with Postgres running. FHFA publishes new prices every quarter
and Census new estimates every autumn, so once a quarter is enough:

    python -m pipeline.load_metro
"""

import pandas as pd
import psycopg

from pipeline.census import fetch_estimates
from pipeline.db import connect, create_tables
from pipeline.fhfa import fetch_prices

# As in pipeline.load: a row is written, and loaded_at changes, only when something is different.
UPSERT_PRICES = """
    INSERT INTO raw.fhfa_metro_prices AS stored (metro_code, metro_name, year, quarter, price_index)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (metro_code, year, quarter) DO UPDATE
        SET metro_name = excluded.metro_name, price_index = excluded.price_index, loaded_at = now()
        WHERE (stored.metro_name, stored.price_index)
            IS DISTINCT FROM (excluded.metro_name, excluded.price_index)
"""

# One statement for both tables of Census estimates: {place} is metro or district.
UPSERT_ESTIMATES = """
    INSERT INTO raw.acs_{place}_estimates AS stored
        ({place}_code, {place}_name, year, measure, estimate, margin_of_error)
    VALUES (%s, %s, %s, %s, %s, %s)
    ON CONFLICT ({place}_code, year, measure) DO UPDATE
        SET {place}_name = excluded.{place}_name, estimate = excluded.estimate,
            margin_of_error = excluded.margin_of_error, loaded_at = now()
        WHERE (stored.{place}_name, stored.estimate, stored.margin_of_error)
            IS DISTINCT FROM (excluded.{place}_name, excluded.estimate, excluded.margin_of_error)
"""
UPSERT_METRO_ESTIMATES = UPSERT_ESTIMATES.format(place="metro")
UPSERT_DISTRICT_ESTIMATES = UPSERT_ESTIMATES.format(place="district")


def to_rows(table: pd.DataFrame) -> list[tuple]:
    """Return the table as a list of rows, with None where a value is missing."""
    # NUMERIC would store NaN as a number, so blanks become None (NULL).
    return [
        tuple(None if pd.isna(value) else value for value in row)
        for row in table.itertuples(index=False, name=None)
    ]


def upsert(conn: psycopg.Connection, statement: str, table: pd.DataFrame) -> int:
    """Insert new rows, update changed ones, and return how many rows changed."""
    with conn.cursor() as cursor:
        cursor.executemany(statement, to_rows(table))
        return cursor.rowcount


def load_metro(conn: psycopg.Connection, prices=fetch_prices, estimates=fetch_estimates) -> dict[str, int]:
    """Load both sources and return the changed rows per table. The caller commits."""
    create_tables(conn)
    metros, districts = estimates()
    return {
        "fhfa_metro_prices": upsert(conn, UPSERT_PRICES, prices()),
        "acs_metro_estimates": upsert(conn, UPSERT_METRO_ESTIMATES, metros),
        "acs_district_estimates": upsert(conn, UPSERT_DISTRICT_ESTIMATES, districts),
    }


def main() -> None:
    with connect() as conn:
        for table, changed in load_metro(conn).items():
            print(f"{table}: {changed} rows changed")


if __name__ == "__main__":
    main()
