"""Tests for the SHAP explanation of the gradient boosting model."""

import numpy as np
import pandas as pd
import pytest

from pipeline.change import change_ahead
from pipeline.explain import average_push, explain_forecast
from pipeline.models import gradient_boosting


def rate_driven_table(months=90):
    """Prices whose next monthly change depends only on the mortgage rate."""
    rates = 6 + 2 * np.sin(np.arange(months) / 5)
    prices = [100.0]
    for rate in rates[:-1]:
        prices.append(prices[-1] * (1 + (8 - rate) / 100))
    dates = pd.date_range("2000-01-01", periods=months, freq="MS")
    return pd.DataFrame({"date": dates, "house_prices": prices, "mortgage_rate": rates})


def test_the_parts_add_up_to_the_forecast():
    known = rate_driven_table()
    past_changes = change_ahead(known["house_prices"], 3).iloc[:-3]

    parts = explain_forecast(known, past_changes)

    assert parts.index.tolist() == ["average", "price_change", "mortgage_rate", "rate_change"]
    assert parts.sum() == pytest.approx(gradient_boosting(known, past_changes))


def test_the_input_that_drives_the_prices_gets_the_largest_push():
    known = rate_driven_table()

    pushes = average_push(known, change_ahead(known["house_prices"], 1).iloc[:-1])

    assert pushes.index[0] == "mortgage_rate"
