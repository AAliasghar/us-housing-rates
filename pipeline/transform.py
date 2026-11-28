"""Reshape series: weekly to monthly, and several series joined by month."""

import pandas as pd


def to_monthly(table: pd.DataFrame) -> pd.DataFrame:
    """Return one row per month: the average value, and how many values it was built from.

    Input has the columns date and value. Output has date (the 1st of each month, sorted),
    value and observations. NaN values are skipped; a month with only NaN keeps its row
    with a NaN value and 0 observations.
    """
    month = table["date"].dt.to_period("M").dt.to_timestamp()
    groups = table["value"].groupby(month)

    averages = groups.mean()
    observations = groups.count()

    monthly = pd.DataFrame(
        {
            "date": averages.index,
            "value": averages.values,
            "observations": observations.values,
        }
    )
    return monthly


def join_series(tables: dict) -> pd.DataFrame:
    """Join monthly (date, value) tables side by side, one column per name, by month.

    Only months present in every table are kept, sorted by date.
    Raises ValueError when a table is not monthly or has a month twice, because a wrong
    join would otherwise go unnoticed.
    """
    joined = None

    for name, table in tables.items():
        if not (table["date"].dt.day == 1).all():
            raise ValueError("'" + name + "' is not monthly: every date must be the 1st of a month")
        if table["date"].duplicated().any():
            raise ValueError("'" + name + "' has the same month twice")

        part = table[["date", "value"]].rename(columns={"value": name})

        if joined is None:
            joined = part
        else:
            joined = joined.merge(part, on="date", how="inner")

    joined = joined.sort_values("date").reset_index(drop=True)
    return joined
