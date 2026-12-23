"""Tests for the summary of price changes after big rate moves."""

import pandas as pd
import pytest

from pipeline.results import median_changes


def test_each_group_gets_its_own_median():
    # The rate jumps from 5 to 7 in month 20 and back to 5 in month 40. Prices are flat,
    # except for one step of +10 % in the month after the jump.
    rates = [5.0] * 20 + [7.0] * 20 + [5.0] * 20
    prices = [100.0] * 21 + [110.0] * 39
    dates = pd.date_range("2000-01-01", periods=60, freq="MS")
    table = pd.DataFrame({"date": dates, "house_prices": prices, "mortgage_rate": rates})

    result = median_changes(table, waits=[3, 6])

    assert result.index.tolist() == ["big_rise", "big_fall", "any_month"]
    assert result["events"].tolist() == [1, 1, 60]
    # Only the rise is followed by the step; in most months nothing happens within 6 months.
    assert result["3m"].tolist() == pytest.approx([10.0, 0.0, 0.0])
    assert result["6m"].tolist() == pytest.approx([10.0, 0.0, 0.0])
