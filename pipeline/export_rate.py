"""Give the page the newest monthly mortgage rate, so the slider starts there.

Run it from the project folder, after python -m pipeline.load:

    python -m pipeline.export_rate

The rate is the average of the weekly values FRED has for its newest month. It is Freddie Mac's
survey and not public domain, so the files are ignored by Git and stay on this computer.
Without them the page starts at a round 7 %.
"""

import json
from datetime import date
from pathlib import Path

from pipeline.db import connect

PROJECT = Path(__file__).resolve().parent.parent
# The first folder is copied into every new build of the page; the second is the finished page.
FOLDERS = [PROJECT / "web" / "public" / "data", PROJECT / "site" / "data"]
FILE_NAME = "rate.json"

NEWEST_MONTH = """
    SELECT date, value, observations FROM {schema}.int_observations_monthly
    WHERE series_id = 'MORTGAGE30US' AND value IS NOT NULL
    ORDER BY date DESC
    LIMIT 1
"""


def read_rate(conn, schema: str = "analytics") -> dict:
    """Return the newest month with its average rate in percent and the number of weeks in it."""
    row = conn.execute(NEWEST_MONTH.format(schema=schema)).fetchone()
    if row is None:
        raise ValueError("There is no mortgage rate yet. Run pipeline.load and the dbt build first.")
    month, rate, weeks = row
    return {"rate": round(float(rate), 2), "year": month.year, "month": month.month, "weeks": weeks}


def write_rate(rate: dict, folders: list[Path] = FOLDERS) -> list[Path]:
    """Write the file into each folder that exists, and return where it is now."""
    targets = [folder / FILE_NAME for folder in folders if folder.is_dir()]
    for target in targets:
        target.write_text(json.dumps(rate) + "\n", encoding="utf-8", newline="\n")
    return targets


def main() -> None:
    with connect() as conn:
        rate = read_rate(conn)
    month = date(rate["year"], rate["month"], 1)
    print(f"{month:%B %Y}: {rate['rate']:.2f} %, the average of {rate['weeks']} weekly rates")
    for target in write_rate(rate):
        print(f"Saved {target}")


if __name__ == "__main__":
    main()
