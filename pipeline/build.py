"""Build the joined monthly table: download, make monthly, join, save.

Run from the project folder with ``python -m pipeline.build``.
"""

from pipeline.fred import fetch_series
from pipeline.store import save_table
from pipeline.transform import join_series, to_monthly

# data/ is in .gitignore, so downloaded data is never committed.
OUTPUT_PATH = "data/joined.csv"


def build(path=OUTPUT_PATH, fetch=fetch_series):
    """Download house prices and mortgage rates, join them by month, save and return the table.

    `fetch` is replaceable so that tests run without the internet.
    """
    house_prices = fetch("HPIPONM226S")
    weekly_rate = fetch("MORTGAGE30US")

    mortgage_rate = to_monthly(weekly_rate)
    joined = join_series({"house_prices": house_prices, "mortgage_rate": mortgage_rate})

    save_table(joined, path)
    return joined


if __name__ == "__main__":
    result = build()
    first = result["date"].min().strftime("%Y-%m")
    last = result["date"].max().strftime("%Y-%m")
    print(f"Saved {len(result)} months ({first} to {last}) to {OUTPUT_PATH}")
