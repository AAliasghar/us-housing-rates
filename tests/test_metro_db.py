"""Integration tests for the metro tables: the load, and a real dbt build. They need Postgres."""

import pandas as pd
import pytest

from pipeline.census import COLUMNS as ESTIMATE_COLUMNS
from pipeline.dbt_runner import dbt_args, run_dbt
from pipeline.fhfa import COLUMNS as PRICE_COLUMNS
from pipeline.load_metro import UPSERT_DISTRICT_ESTIMATES, UPSERT_METRO_ESTIMATES, UPSERT_PRICES, load_metro, to_rows

pytestmark = pytest.mark.integration


def prices(code, name, indexes, start=(2025, 1)):
    """One row per quarter, beginning at `start`."""
    first = start[0] * 4 + start[1] - 1
    return [(code, name, (first + i) // 4, (first + i) % 4 + 1, index) for i, index in enumerate(indexes)]


def estimates(code, name, home_value, income, year=2025):
    return [
        (code, name, year, "home_value", home_value, 5000.0),
        (code, name, year, "household_income", income, 2000.0),
        (code, name, year, "rent", 1200.0, 50.0),
    ]


# 2025 has the average 100, and the newest quarter is 2026 Q1.
STEADY = [98.0, 99.0, 101.0, 102.0, 110.0]

PRICES = pd.DataFrame(
    prices("10001", "Good, TX", STEADY)
    + prices("10180", "Abilene, TX", STEADY)
    + prices("10002", "Redrawn, TX", STEADY)
    + prices("10003", "No Survey, TX", STEADY)
    + prices("10004", "Gap in 2025, TX", [98.0, None, 101.0, 102.0, 110.0])
    + prices("10005", "Too few sales now, TX", [98.0, 99.0, 101.0, 102.0, None]),
    columns=PRICE_COLUMNS,
)
ESTIMATES = pd.DataFrame(
    estimates("10001", "Good, TX", 200_000.0, 80_000.0)
    + estimates("10180", "Abilene, TX", 200_000.0, 80_000.0)
    + estimates("10001", "Good, TX", 150_000.0, 70_000.0, year=2024)
    + estimates("10002", "Redrawn-Larger, TX", 200_000.0, 80_000.0)
    + estimates("10004", "Gap in 2025, TX", 200_000.0, 80_000.0)
    + estimates("10005", "Too few sales now, TX", 200_000.0, 80_000.0),
    columns=ESTIMATE_COLUMNS,
)

# Real codes, because the list of districts per metro area is part of the project: the first three
# are in Abilene, TX (10180) and in Akron, OH (10420), the last one is in the countryside.
DISTRICTS = pd.DataFrame(
    estimates("4802700", "In Abilene", 238_000.0, 74_000.0)
    + estimates("4802700", "In Abilene", 200_000.0, 70_000.0, year=2024)
    + estimates("3901100", "In Akron, which is not on the page", 267_000.0, 82_000.0)
    + estimates("4703100", "Countryside", 150_000.0, 50_000.0),
    columns=ESTIMATE_COLUMNS,
)


def test_a_second_load_changes_nothing_and_a_revision_changes_one_row(db):
    def load(table):
        return load_metro(db, prices=lambda: table, estimates=lambda: (ESTIMATES, DISTRICTS))["fhfa_metro_prices"]

    # Codes that do not exist in the real data, so this also works in a filled database.
    first = PRICES.assign(metro_code="test" + PRICES["metro_code"])
    revised = first.copy()
    revised.loc[0, "price_index"] = 98.5

    assert load(first) == len(PRICES)
    assert load(first) == 0
    assert load(revised) == 1


@pytest.fixture(scope="module")
def built(throwaway_schemas):
    """Build the dbt models from the small data set above, and yield (conn, schema)."""
    conn, raw_schema, schema = throwaway_schemas
    with conn.cursor() as cursor:
        cursor.executemany(UPSERT_PRICES.replace("raw.", f"{raw_schema}."), to_rows(PRICES))
        cursor.executemany(UPSERT_METRO_ESTIMATES.replace("raw.", f"{raw_schema}."), to_rows(ESTIMATES))
        cursor.executemany(UPSERT_DISTRICT_ESTIMATES.replace("raw.", f"{raw_schema}."), to_rows(DISTRICTS))
    run_dbt(dbt_args("build"))
    yield conn, schema


def test_the_home_value_moves_with_the_index_since_the_survey_year(built):
    conn, schema = built
    query = f"SELECT survey_year, price_year, price_quarter, price_growth, home_price FROM {schema}.metro_affordability"
    [(survey_year, year, quarter, growth, home_price)] = conn.execute(query + " WHERE metro_code = '10001'").fetchall()

    assert (survey_year, year, quarter) == (2025, 2026, 1)
    assert float(growth) == pytest.approx(1.10)
    assert home_price == 220_000


@pytest.mark.parametrize("code", ["10002", "10003", "10004", "10005"])
def test_a_metro_area_without_a_safe_match_is_left_out(built, code):
    conn, schema = built
    assert conn.execute(f"SELECT * FROM {schema}.metro_affordability WHERE metro_code = '{code}'").fetchall() == []


def test_a_district_is_kept_with_the_newest_survey_when_its_metro_area_is_on_the_page(built):
    conn, schema = built
    query = f"SELECT metro_code, district_code, survey_year, home_value FROM {schema}.district_affordability"
    assert conn.execute(query).fetchall() == [("10180", "4802700", 2025, 238_000)]


@pytest.mark.parametrize("home_value, income, is_kept", [
    (3_000_000.0, 250_000.0, True),
    (3_000_001.0, 200_000.0, False),
    (900_000.0, 250_001.0, False),
    (None, 80_000.0, False),
])
def test_a_value_above_the_limit_of_the_survey_is_not_used(throwaway_schemas, built, home_value, income, is_kept):
    conn, raw_schema, schema = throwaway_schemas
    rows = to_rows(pd.DataFrame(estimates("4802700", "In Abilene", home_value, income), columns=ESTIMATE_COLUMNS))
    with conn.cursor() as cursor:
        cursor.executemany(UPSERT_DISTRICT_ESTIMATES.replace("raw.", f"{raw_schema}."), rows)

    run_dbt(dbt_args("run", select="district_affordability"))

    found = conn.execute(f"SELECT * FROM {schema}.district_affordability WHERE district_code = '4802700'").fetchall()
    assert len(found) == is_kept
