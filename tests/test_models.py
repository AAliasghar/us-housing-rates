"""Tests for the model inputs and the two models, on small made-up tables."""

import numpy as np
import pandas as pd
import pytest

from pipeline.change import change_ahead
from pipeline.evaluate import walk_forward
from pipeline.models import gradient_boosting, linear_regression, make_features


def monthly(prices, rates):
    """A joined table with these house prices and mortgage rates, one month apart."""
    dates = pd.date_range("2000-01-01", periods=len(prices), freq="MS")
    return pd.DataFrame({"date": dates, "house_prices": prices, "mortgage_rate": rates})


def random_table(months=80):
    """Prices and rates that wander at random, the same on every run."""
    rng = np.random.default_rng(seed=1)
    return monthly(100 * np.cumprod(1 + rng.normal(0.003, 0.01, months)), 6 + np.cumsum(rng.normal(0, 0.1, months)))


def test_features_compare_each_month_with_earlier_ones():
    # Rates rise by 0.1 a month, so 12 months later they are 1.2 higher.
    table = monthly([100.0] * 12 + [110.0, 121.0], [5 + 0.1 * month for month in range(14)])

    last = make_features(table, horizon=1).iloc[-1]

    # 110 -> 121 is +10 %
    assert last["price_change"] == pytest.approx(10.0)
    assert last["mortgage_rate"] == pytest.approx(6.3)
    assert last["rate_change"] == pytest.approx(1.2)


def test_features_do_not_change_when_later_months_arrive():
    table = random_table()

    early = make_features(table.iloc[:50], horizon=6)
    late = make_features(table, horizon=6).iloc[:50]

    pd.testing.assert_frame_equal(early, late)


def test_linear_regression_finds_a_rule_that_is_really_there():
    # The next month's price change is always 10 minus the mortgage rate.
    rates = 6 + np.sin(np.arange(60)) + 0.5 * np.cos(np.arange(60) * 2.3)
    prices = [100.0]
    for rate in rates[:-1]:
        prices.append(prices[-1] * (1 + (10 - rate) / 100))

    results = walk_forward(monthly(prices, rates), linear_regression, horizon=1, min_past=30)

    assert results["predicted"].tolist() == pytest.approx(results["actual"].tolist(), abs=1e-6)


def test_gradient_boosting_learns_a_step_that_a_straight_line_cannot_follow():
    # Prices rise by 2 % after a month with a rate below 6, and by 0 % otherwise.
    rates = 6 + 2 * np.sin(np.arange(120) * 0.7)
    prices = [100.0]
    for rate in rates[:-1]:
        prices.append(prices[-1] * (1.02 if rate < 6 else 1.0))
    table = monthly(prices, rates)

    errors = {}
    for predict in (gradient_boosting, linear_regression):
        results = walk_forward(table, predict, horizon=1, min_past=80)
        errors[predict] = (results["actual"] - results["predicted"]).abs().mean()

    assert errors[gradient_boosting] < errors[linear_regression] / 5


def test_gradient_boosting_gives_the_same_forecast_every_time():
    table = random_table()
    past_changes = change_ahead(table["house_prices"], 3).iloc[:-3]

    assert gradient_boosting(table, past_changes) == gradient_boosting(table, past_changes)


@pytest.mark.parametrize("predict", [linear_regression, gradient_boosting])
def test_changing_the_future_never_changes_a_forecast(predict):
    table = random_table()
    changed = table.copy()
    changed.loc[60:, ["house_prices", "mortgage_rate"]] = [500.0, 20.0]

    before = walk_forward(table, predict, horizon=3, min_past=30)
    after = walk_forward(changed, predict, horizon=3, min_past=30)

    known = before["date"] < table["date"].iloc[60]
    assert known.sum() == 28
    assert before.loc[known, "predicted"].tolist() == after.loc[known, "predicted"].tolist()
