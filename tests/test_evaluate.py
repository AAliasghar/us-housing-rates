"""Tests for the forward-in-time test and the error measure, on small made-up tables."""

import pandas as pd
import pytest

from pipeline.baselines import same_as_last, usual_change
from pipeline.evaluate import improvement, mean_absolute_error, walk_forward


def monthly(prices):
    """A joined table with these house prices, one month apart, and a constant mortgage rate."""
    dates = pd.date_range("2020-01-01", periods=len(prices), freq="MS")
    return pd.DataFrame({"date": dates, "house_prices": [float(p) for p in prices], "mortgage_rate": 6.5})


def test_one_forecast_is_compared_with_what_really_happened():
    # Horizon 1, 2 past changes needed: the only month that can be tested is March.
    results = walk_forward(monthly([100, 110, 121, 108.9]), lambda known, past: 5.0, horizon=1, min_past=2)

    assert results["date"].tolist() == [pd.Timestamp("2020-03-01")]
    assert results["predicted"].tolist() == [5.0]
    # 121 -> 108.9 is -10 %
    assert results["actual"].tolist() == pytest.approx([-10.0])


def test_a_forecast_sees_only_the_months_up_to_its_own():
    seen = []

    def spy(known, past_changes):
        seen.append((known["date"].max(), len(known), len(past_changes)))
        return 0.0

    results = walk_forward(monthly(range(100, 110)), spy, horizon=2, min_past=3)

    assert [last for last, _, _ in seen] == results["date"].tolist()
    # With 5 months known, the 2-month changes from month 1, 2 and 3 have finished; those
    # from month 4 and 5 have not.
    assert seen[0][1:] == (5, 3)
    assert seen[1][1:] == (6, 4)


@pytest.mark.parametrize("predict", [usual_change, same_as_last])
def test_changing_the_future_never_changes_a_forecast(predict):
    prices = [100, 103, 101, 108, 112, 109, 115, 120, 118, 125, 131, 128]
    changed = prices[:7] + [900, 5, 700, 3, 800]

    before = walk_forward(monthly(prices), predict, horizon=2, min_past=2)
    after = walk_forward(monthly(changed), predict, horizon=2, min_past=2)

    known = before["date"] <= pd.Timestamp("2020-07-01")
    assert known.sum() == 4
    assert before.loc[known, "predicted"].tolist() == after.loc[known, "predicted"].tolist()


def test_the_last_months_are_not_scored_because_their_change_is_not_known_yet():
    results = walk_forward(monthly(range(100, 112)), usual_change, horizon=3, min_past=2)

    assert results["date"].max() == pd.Timestamp("2020-09-01")
    assert results["actual"].notna().all()


def test_a_missing_month_is_refused():
    table = monthly(range(100, 112)).drop(index=5)

    # Rows are counted as months, so a gap would quietly compare the wrong ones.
    with pytest.raises(ValueError, match="every month"):
        walk_forward(table, usual_change, horizon=1, min_past=2)


def test_a_table_too_short_for_one_forecast_is_refused():
    with pytest.raises(ValueError, match="at least 8 months, got 7"):
        walk_forward(monthly(range(100, 107)), usual_change, horizon=3, min_past=2)


def test_mean_absolute_error_is_the_average_size_of_the_misses():
    # Misses of 1, 2 and 3: (1 + 2 + 3) / 3 = 2
    assert mean_absolute_error([5.0, 5.0, 5.0], [4.0, 3.0, 2.0]) == pytest.approx(2.0)


def test_misses_in_opposite_directions_do_not_cancel_out():
    # +3 and -3 would average to 0, which would look like a perfect forecast.
    assert mean_absolute_error([5.0, 5.0], [8.0, 2.0]) == pytest.approx(3.0)


def test_a_perfect_forecast_has_no_error():
    assert mean_absolute_error([1.5, -2.0], [1.5, -2.0]) == 0


@pytest.mark.parametrize("actual, predicted", [([], []), ([1.0, 2.0], [1.0])])
def test_nothing_to_compare_or_different_lengths_are_refused(actual, predicted):
    with pytest.raises(ValueError, match="same number of values"):
        mean_absolute_error(actual, predicted)


def test_a_smaller_error_than_the_baseline_is_an_improvement():
    # From 4 to 3 the error shrinks by 1, and 1 is 25 % of 4.
    assert improvement(baseline_error=4.0, model_error=3.0) == pytest.approx(25.0)


def test_a_larger_error_is_a_negative_improvement():
    assert improvement(baseline_error=4.0, model_error=5.0) == pytest.approx(-25.0)
