"""Test forecasts of house price changes forward in time, and measure how far off they are."""

import pandas as pd

from pipeline.change import change_ahead

# Ten years of known changes before the first forecast, so no method starts on a handful of months.
MIN_PAST = 120


def walk_forward(table: pd.DataFrame, predict, horizon: int, min_past: int = MIN_PAST) -> pd.DataFrame:
    """Forecast the house price change over `horizon` months, one month after another.

    `table` has the columns date, house_prices and mortgage_rate, one row per month.
    For each month, `predict(known, past_changes)` returns the forecast in %:

    - known: the rows up to and including that month, never a later one;
    - past_changes: every `horizon`-month change that had already finished by then.

    Returns one row per forecast with date, predicted and actual. Raises ValueError when a
    month is missing or the table is too short for a single forecast.
    """
    months = table["date"].dt.to_period("M").astype("int64")
    if not (months.diff().dropna() == 1).all():
        raise ValueError("every month must be there exactly once, in order")
    needed = min_past + 2 * horizon
    if len(table) < needed:
        raise ValueError(f"needs at least {needed} months, got {len(table)}")

    changes = change_ahead(table["house_prices"], horizon)
    results = []
    # The last `horizon` months are left out: what really happened after them is not known yet.
    for row in range(horizon + min_past - 1, len(table) - horizon):
        known = table.iloc[: row + 1]
        # A change that starts at row s ends at row s + horizon. Later starts than
        # row - horizon end in the future, so using them would be look-ahead bias.
        past_changes = changes.iloc[: row - horizon + 1]
        results.append(
            {"date": table["date"].iloc[row], "predicted": predict(known, past_changes), "actual": changes.iloc[row]}
        )
    return pd.DataFrame(results)


def mean_absolute_error(actual, predicted) -> float:
    """Return how far the forecasts are off on average, in the unit of the inputs.

    A miss of +3 and a miss of -3 both count as 3, so they cannot cancel each other out.
    Raises ValueError when there are no forecasts or the two lengths differ.
    """
    actual, predicted = list(actual), list(predicted)
    if not actual or len(actual) != len(predicted):
        raise ValueError(f"needs the same number of values, at least 1: got {len(actual)} and {len(predicted)}")
    total = 0
    for real, forecast in zip(actual, predicted):
        total += abs(real - forecast)
    return total / len(actual)


def improvement(baseline_error: float, model_error: float) -> float:
    """Return how many percent smaller the model's error is than the baseline's.

        improvement(4.0, 3.0) -> 25.0      a quarter smaller: better
        improvement(4.0, 5.0) -> -25.0     a quarter larger: worse
    """
    return (baseline_error - model_error) / baseline_error * 100
