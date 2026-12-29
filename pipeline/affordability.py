"""How much of a typical income the mortgage on a typical home takes, per metro area.

Plain arithmetic, no model and no forecast. The page in web/ does the same calculation, and
tests/payment_cases.json holds the examples both must agree on.

Run it from the project folder, after python -m pipeline.load_metro and
python -m pipeline.dbt_runner build:

    python -m pipeline.affordability              # at 7 %
    python -m pipeline.affordability --rate 6.5
"""

import argparse

import pandas as pd

from pipeline.db import connect

# A round example, not a quote: the mortgage rate survey is copyrighted by Freddie Mac.
EXAMPLE_RATE = 7.0
DOWN_PAYMENT = 20.0
YEARS = 30

# The US housing department calls a household "cost burdened" above 30 % of its income.
BURDEN_LIMIT = 30.0

QUERY = "SELECT metro_name, home_price, household_income FROM {schema}.metro_affordability ORDER BY metro_name"


def monthly_payment(loan: float, rate: float, years: int = YEARS) -> float:
    """Return the fixed monthly payment that pays off `loan` in `years`.

    `rate` is the yearly interest in percent. Taxes and insurance are not included.
    """
    months = years * 12
    monthly_rate = rate / 100 / 12
    # Without interest the formula below would divide by zero.
    if monthly_rate == 0:
        return loan / months
    return loan * monthly_rate / (1 - (1 + monthly_rate) ** -months)


def share_of_income(payment: float, yearly_income: float) -> float:
    """Return the monthly payment as a percentage of the monthly income before tax."""
    return payment / (yearly_income / 12) * 100


def add_payments(
    metros: pd.DataFrame, rate: float, down_payment: float = DOWN_PAYMENT, years: int = YEARS
) -> pd.DataFrame:
    """Return the table with two more columns: payment and share (of income, in percent)."""
    loan = metros["home_price"] * (1 - down_payment / 100)
    payment = monthly_payment(loan, rate, years)
    return metros.assign(payment=payment, share=share_of_income(payment, metros["household_income"]))


def read_metros(conn, schema: str = "analytics") -> pd.DataFrame:
    """Read the home price and income of every metro area."""
    rows = conn.execute(QUERY.format(schema=schema)).fetchall()
    table = pd.DataFrame(rows, columns=["metro_name", "home_price", "household_income"])
    return table.astype({"home_price": float, "household_income": float})


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Compare mortgage payments with incomes per metro area.")
    parser.add_argument("--rate", type=float, default=EXAMPLE_RATE, help="yearly mortgage rate in percent")
    rate = parser.parse_args(argv).rate

    with connect() as conn:
        metros = read_metros(conn)

    print(f"{len(metros)} metro areas, {DOWN_PAYMENT:.0f} % down payment, {YEARS} years, without taxes and insurance")
    for step in [-2, -1, 0, 1, 2]:
        share = add_payments(metros, rate + step)["share"]
        above = (share > BURDEN_LIMIT).sum()
        print(
            f"at {rate + step:.2f} %: median share of income {share.median():.1f} %, "
            f"above {BURDEN_LIMIT:.0f} % in {above} of {len(share)}"
        )

    ranked = add_payments(metros, rate).sort_values("share")
    for title, rows in [("Lowest share", ranked.head(5)), ("Highest share", ranked.tail(5)[::-1])]:
        print(f"\n{title} at {rate:.2f} %")
        for metro in rows.itertuples():
            print(f"  {metro.share:5.1f} %  ${metro.payment:,.0f} a month  {metro.metro_name}")


if __name__ == "__main__":
    main()
