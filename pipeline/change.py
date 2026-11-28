"""Percentage change from each month to N months later."""

import pandas as pd


def change_ahead(values: pd.Series, months: int) -> pd.Series:
    """Return, for each row, the % change from that row to `months` rows later.

    Rows must be one month apart with no gaps. The last `months` rows are NaN, never 0.
    Raises ValueError when `months` is below 1.
    """
    if months < 1:
        raise ValueError(f"months must be at least 1, got {months}")

    later = values.shift(-months)
    return (later - values) / values * 100
