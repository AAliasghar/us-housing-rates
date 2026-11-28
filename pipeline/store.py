"""Save tables to CSV and read them back, so later steps need not download again."""

from pathlib import Path

import pandas as pd


def save_table(table: pd.DataFrame, path) -> None:
    """Write `table` to a CSV file at `path`, creating missing folders."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False)


def load_table(path) -> pd.DataFrame:
    """Read a table written by save_table, with the date column parsed as dates."""
    table = pd.read_csv(path)
    # CSV stores only text, so dates must be parsed again.
    table["date"] = pd.to_datetime(table["date"])
    return table
