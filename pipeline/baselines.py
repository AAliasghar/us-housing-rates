"""Simple forecasts without a model. A model is only useful if it beats the best of them.

Each function has the shape walk_forward expects: (known, past_changes) -> forecast in %.
"""

import pandas as pd


def usual_change(known: pd.DataFrame, past_changes: pd.Series) -> float:
    """Forecast the average of all changes so far."""
    return float(past_changes.mean())


def same_as_last(known: pd.DataFrame, past_changes: pd.Series) -> float:
    """Forecast that the latest finished change repeats itself."""
    return float(past_changes.iloc[-1])
