"""Tests for pipeline.affordability: the payment formula and the share of income."""

import json
from pathlib import Path

import pandas as pd
import pytest

from pipeline.affordability import add_payments, monthly_payment, share_of_income

# The page in web/ is tested with the same file, so both calculations must agree.
CASES = json.loads((Path(__file__).parent / "payment_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES)
def test_monthly_payment(case):
    assert monthly_payment(case["loan"], case["rate"], case["years"]) == pytest.approx(case["payment"], abs=0.005)


@pytest.mark.parametrize("rate, years", [(3, 15), (7, 30), (12.5, 30)])
def test_the_payments_pay_off_the_loan_exactly(rate, years):
    """Pay month by month, without the formula: after the last payment nothing is left."""
    payment = monthly_payment(250_000, rate, years)
    debt = 250_000
    for _ in range(years * 12):
        debt = debt * (1 + rate / 100 / 12) - payment

    assert debt == pytest.approx(0, abs=0.01)


def test_share_of_income_compares_a_month_with_a_month():
    assert share_of_income(payment=1500, yearly_income=60_000) == pytest.approx(30)


def test_add_payments_borrows_the_price_without_the_down_payment():
    metros = pd.DataFrame({"home_price": [250_000.0], "household_income": [80_000.0]})

    row = add_payments(metros, rate=7, down_payment=20).iloc[0]

    assert row["payment"] == pytest.approx(1330.60, abs=0.005)  # a loan of 200,000
    assert row["share"] == pytest.approx(1330.60 / (80_000 / 12) * 100, abs=0.001)
