"""Tests for the comparison of forecasts and for reading the monthly table."""

from datetime import date

import pandas as pd
import pytest

from pipeline.forecast import improvements, load_joined, score_table


def test_score_table_has_one_row_per_horizon_and_one_error_per_method():
    dates = pd.date_range("2020-01-01", periods=12, freq="MS")
    # No price change at all, so a forecast of 0 is perfect and a forecast of 2 is always off by 2.
    table = pd.DataFrame({"date": dates, "house_prices": 100.0, "mortgage_rate": 6.5})
    methods = {"zero": lambda known, past: 0.0, "two": lambda known, past: 2.0}

    scores = score_table(table, methods, horizons=[1, 3], min_past=2)

    assert scores.index.tolist() == [1, 3]
    assert scores["forecasts"].tolist() == [9, 5]
    assert scores["zero"].tolist() == [0.0, 0.0]
    assert scores["two"].tolist() == [2.0, 2.0]


def test_a_model_is_compared_with_the_best_baseline_of_each_horizon():
    scores = pd.DataFrame({"first": [4.0, 9.0], "second": [5.0, 8.0], "model": [3.0, 10.0]}, index=[3, 12])

    better = improvements(scores, models=["model"], baselines=["first", "second"])

    # 3 months: the best baseline is 4, and 3 is 25 % less. 12 months: it is 8, and 10 is 25 % more.
    assert better["model"].tolist() == pytest.approx([25.0, -25.0])


@pytest.mark.integration
def test_load_joined_returns_sorted_months_with_real_numbers(db):
    db.execute("CREATE SCHEMA test_forecast")
    db.execute("CREATE TABLE test_forecast.joined_monthly (date DATE, house_prices NUMERIC, mortgage_rate NUMERIC)")
    with db.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO test_forecast.joined_monthly VALUES (%s, %s, %s)",
            [(date(2024, 2, 1), 402.5, 6.77), (date(2024, 1, 1), 400.0, 6.64)],
        )

    table = load_joined(db, schema="test_forecast")

    assert table["date"].tolist() == [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")]
    assert table["house_prices"].tolist() == [400.0, 402.5]
    assert table["mortgage_rate"].dtype == float
