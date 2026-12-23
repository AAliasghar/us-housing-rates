"""Print the main result of the event analysis: price changes after big moves in the mortgage rate.

Run it from the project folder, with Postgres running and the dbt models built:

    python -m pipeline.results
"""

import pandas as pd

from pipeline.after_events import changes_after
from pipeline.change import change_ahead
from pipeline.db import connect
from pipeline.events import big_moves
from pipeline.forecast import HORIZONS, load_joined

# A big move is at least this many percentage points within 12 months.
BIG_MOVE = 1.0


def median_changes(table: pd.DataFrame, waits=HORIZONS) -> pd.DataFrame:
    """Return the median % change in house prices after big rises, big falls and any month.

    One row per group, with the number of events and one column per wait. "Any month" is
    the comparison: prices usually rise, so a rise after an event means nothing by itself.
    """
    prices, rate = table["house_prices"], table["mortgage_rate"]
    groups = {
        "big_rise": changes_after(prices, big_moves(rate, points=BIG_MOVE), waits),
        "big_fall": changes_after(prices, big_moves(rate, points=-BIG_MOVE), waits),
        "any_month": pd.DataFrame({f"{months}m": change_ahead(prices, months) for months in waits}),
    }
    rows = {name: {"events": len(changes), **changes.median()} for name, changes in groups.items()}
    return pd.DataFrame.from_dict(rows, orient="index").astype({"events": int})


def main() -> None:
    with connect() as conn:
        table = load_joined(conn)
    print(f"{len(table)} months, {table['date'].min():%Y-%m} to {table['date'].max():%Y-%m}")
    print("Median % change in house prices after a big move in the mortgage rate:")
    print(median_changes(table).round(1).to_string())


if __name__ == "__main__":
    main()
