"""Write the data files of the page in web/ from metro_affordability and district_affordability.

Run it from the project folder, after python -m pipeline.dbt_runner build:

    python -m pipeline.export_metro

The files are part of the repo, so the page can be built without a database. All of it comes
from public domain sources (FHFA and the Census Bureau).
"""

import json
from pathlib import Path

from pipeline.db import connect

DATA = Path(__file__).resolve().parent.parent / "web" / "public" / "data"
TARGET = DATA / "metros.json"
DISTRICT_TARGET = DATA / "districts.json"

COLUMNS = [
    "metro_code", "metro_name", "survey_year", "price_year", "price_quarter", "price_growth", "home_price",
    "home_value", "home_value_margin", "household_income", "household_income_margin", "rent", "rent_margin",
]
PERIOD = ["survey_year", "price_year", "price_quarter"]
DISTRICT_COLUMNS = [
    "district_code", "metro_code", "district_name", "survey_year",
    "home_value", "home_value_margin", "household_income", "household_income_margin",
]


def read_rows(conn, schema: str = "analytics") -> list[dict]:
    """Return every metro area as a dict, sorted by name."""
    query = f"SELECT {', '.join(COLUMNS)} FROM {schema}.metro_affordability ORDER BY metro_name"
    return [dict(zip(COLUMNS, row)) for row in conn.execute(query).fetchall()]


def read_districts(conn, schema: str = "analytics") -> list[dict]:
    """Return every district of a metro area as a dict, sorted by metro area and name."""
    query = (
        f"SELECT {', '.join(DISTRICT_COLUMNS)} FROM {schema}.district_affordability"
        " ORDER BY metro_code, district_name, district_code"
    )
    return [dict(zip(DISTRICT_COLUMNS, row)) for row in conn.execute(query).fetchall()]


def to_number(value):
    """Return a database number as a plain one: 251000.0 becomes 251000, a blank stays None."""
    if value is None:
        return None
    return int(value) if value == int(value) else round(float(value), 4)


def build_page_data(rows: list[dict]) -> dict:
    """Return what the page needs: the period once, then one entry per metro area.

    Raises ValueError when there are no rows, or when they are not all from the same period,
    because the page names one survey year and one quarter for all of them.
    """
    if not rows:
        raise ValueError("metro_affordability is empty. Run pipeline.load_metro and the dbt build first.")
    periods = {tuple(row[column] for column in PERIOD) for row in rows}
    if len(periods) != 1:
        raise ValueError(f"The metro areas are from different periods: {sorted(periods)}")

    metros = [
        {
            "code": row["metro_code"],
            "name": row["metro_name"],
            **{column: to_number(row[column]) for column in COLUMNS[5:]},
        }
        for row in rows
    ]
    return {**dict(zip(PERIOD, periods.pop())), "metros": metros}


def build_district_data(rows: list[dict], survey_year: int) -> list[dict]:
    """Return one entry per district. Raises ValueError when they are not from `survey_year`.

    The page compares the districts with their metro area, so both need the same survey.
    """
    years = {row["survey_year"] for row in rows}
    if years != {survey_year}:
        raise ValueError(f"The districts are from {sorted(years)}, but the metro areas from {survey_year}")
    return [
        {
            "code": row["district_code"],
            "metro": row["metro_code"],
            "name": row["district_name"],
            **{column: to_number(row[column]) for column in DISTRICT_COLUMNS[4:]},
        }
        for row in rows
    ]


def one_per_line(entries: list[dict], indent: str) -> str:
    """Return the entries as JSON with one per line, so a Git diff shows which ones changed."""
    return ",\n".join(indent + json.dumps(entry, ensure_ascii=False) for entry in entries)


def write_districts(districts: list[dict], target: Path = DISTRICT_TARGET) -> None:
    """Write the file with one district per line."""
    target.write_text(f"[\n{one_per_line(districts, '  ')}\n]\n", encoding="utf-8", newline="\n")


def write_page_data(data: dict, target: Path = TARGET) -> None:
    """Write the file with one metro area per line."""
    period = "".join(f'  "{column}": {data[column]},\n' for column in PERIOD)
    target.parent.mkdir(parents=True, exist_ok=True)
    metros = one_per_line(data["metros"], "    ")
    target.write_text(f'{{\n{period}  "metros": [\n{metros}\n  ]\n}}\n', encoding="utf-8", newline="\n")


def main() -> None:
    with connect() as conn:
        data = build_page_data(read_rows(conn))
        districts = build_district_data(read_districts(conn), data["survey_year"])
    write_page_data(data)
    write_districts(districts)
    print(f"Saved {len(data['metros'])} metro areas and {len(districts)} districts to {DATA}")


if __name__ == "__main__":
    main()
