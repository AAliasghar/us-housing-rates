"""Forecasts that learn from past months.

Each forecast has the shape walk_forward expects: (known, past_changes) -> forecast in %.
"""

import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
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


def new_boosting() -> GradientBoostingRegressor:
    """Return an untrained gradient boosting model with the settings used everywhere.

    Small trees with at least a year of months in every leaf, because a few hundred
    overlapping examples are easy to memorise. The settings were fixed before scoring.
    """
    return GradientBoostingRegressor(n_estimators=100, max_depth=2, min_samples_leaf=12, random_state=0)


def fit(model, known: pd.DataFrame, past_changes: pd.Series):
    """Train `model` on the finished changes only.

    Returns the trained model, the inputs it learned from, and the inputs of the latest month.
    """
    # The latest `horizon` months have no finished change yet, so the lengths differ by exactly that.
    horizon = len(known) - len(past_changes)
    features = make_features(known, horizon)
    examples = features.iloc[: len(past_changes)].dropna()
    return model.fit(examples, past_changes.loc[examples.index]), examples, features.iloc[[-1]]


def linear_regression(known: pd.DataFrame, past_changes: pd.Series) -> float:
    """Forecast with a linear regression, fitted again each month."""
    model, _, latest = fit(LinearRegression(), known, past_changes)
    return float(model.predict(latest)[0])


def gradient_boosting(known: pd.DataFrame, past_changes: pd.Series) -> float:
    """Forecast with gradient boosting, fitted again each month."""
    model, _, latest = fit(new_boosting(), known, past_changes)
    return float(model.predict(latest)[0])
