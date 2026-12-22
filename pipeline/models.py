"""Forecasts that learn from past months.

Each function has the shape walk_forward expects: (known, past_changes) -> forecast in %.
"""

import pandas as pd
from sklearn.linear_model import LinearRegression

RATE_CHANGE_MONTHS = 12


def make_features(known: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Return what a model may look at, one row per month. Every column looks only backwards.

    - price_change: % change in house prices over the last `horizon` months;
    - mortgage_rate: the rate in that month;
    - rate_change: change in the rate over the last 12 months, in percentage points.

    The first rows are NaN where there is not enough history.
    """
    prices, rate = known["house_prices"], known["mortgage_rate"]
    before = prices.shift(horizon)
    return pd.DataFrame(
        {
            "price_change": (prices - before) / before * 100,
            "mortgage_rate": rate,
            "rate_change": rate - rate.shift(RATE_CHANGE_MONTHS),
        }
    )


def linear_regression(known: pd.DataFrame, past_changes: pd.Series) -> float:
    """Forecast with a linear regression, fitted again each month on the finished changes only."""
    # The latest `horizon` months have no finished change yet, so the lengths differ by exactly that.
    horizon = len(known) - len(past_changes)
    features = make_features(known, horizon)
    examples = features.iloc[: len(past_changes)].dropna()
    model = LinearRegression().fit(examples, past_changes.loc[examples.index])
    return float(model.predict(features.iloc[[-1]])[0])
