"""Price changes after each big move."""

import pandas as pd

from pipeline.change import change_ahead


def changes_after(values: pd.Series, events: pd.Series, months_list: list) -> pd.DataFrame:
    """Return one row per event and one column per wait (for example "12m"): the % change after it.

    Events too close to the end of the data get NaN for the waits that run past it.
    """
    event_rows = values.index[events]

    columns = {}
    for months in months_list:
        change = change_ahead(values, months)
        columns[f"{months}m"] = change.loc[event_rows]

    # Passing the index keeps the columns even when there are no events.
    return pd.DataFrame(columns, index=event_rows)
