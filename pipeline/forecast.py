"""Compare forecasts of house price changes on the monthly table that dbt builds.

Run it from the project folder, with Postgres running and the dbt models built:

    python -m pipeline.forecast
"""

import pandas as pd
import psycopg
from joblib import Parallel, delayed
from psycopg import sql

from pipeline.baselines import same_as_last, usual_change
from pipeline.db import connect
from pipeline.evaluate import improvement, mean_absolute_error, walk_forward
from pipeline.models import gradient_boosting, linear_regression

# The same waits as the analysis after big rate moves (Stage 2).
HORIZONS = [3, 6, 12, 24]

BASELINES = {"usual_change": usual_change, "same_as_last": same_as_last}
MODELS = {"linear_regression": linear_regression, "gradient_boosting": gradient_boosting}
METHODS = {**BASELINES, **MODELS}


def load_joined(conn: psycopg.Connection, schema: str = "analytics") -> pd.DataFrame:
    """Read joined_monthly as a table with date, house_prices and mortgage_rate, oldest first."""
    query = sql.SQL("SELECT date, house_prices, mortgage_rate FROM {}.joined_monthly ORDER BY date")
    rows = conn.execute(query.format(sql.Identifier(schema))).fetchall()
    table = pd.DataFrame(rows, columns=["date", "house_prices", "mortgage_rate"])
    table["date"] = pd.to_datetime(table["date"])
    # Postgres returns NUMERIC as Decimal, which pandas cannot calculate with efficiently.
    return table.astype({"house_prices": float, "mortgage_rate": float})


def score_horizon(table: pd.DataFrame, methods: dict, horizon: int, **options) -> dict:
    """Return the number of forecasts for one horizon, and each method's mean absolute error."""
    row = {"months_ahead": horizon}
    for name, predict in methods.items():
        results = walk_forward(table, predict, horizon, **options)
        row["forecasts"] = len(results)
        row[name] = mean_absolute_error(results["actual"], results["predicted"])
    return row


def score_table(
    table: pd.DataFrame, methods: dict = METHODS, horizons=HORIZONS, jobs: int = 1, **options
) -> pd.DataFrame:
    """Return one row per horizon: the number of forecasts, and each method's mean absolute error.

    Every method is scored on the same months, so the errors in a row can be compared.
    `jobs` horizons are scored at the same time; `options` are passed on to walk_forward.
    """
    scores = Parallel(n_jobs=jobs)(delayed(score_horizon)(table, methods, h, **options) for h in horizons)
    return pd.DataFrame(scores).set_index("months_ahead")


def improvements(scores: pd.DataFrame, models=MODELS, baselines=BASELINES) -> pd.DataFrame:
    """Return, per horizon, how many percent each model beats the best baseline of that horizon."""
    best = scores[list(baselines)].min(axis=1)
    return pd.DataFrame(
        {name: [improvement(best[months], scores.loc[months, name]) for months in scores.index] for name in models},
        index=scores.index,
    )


def main() -> None:
    with connect() as conn:
        table = load_joined(conn)
    print(f"{len(table)} months, {table['date'].min():%Y-%m} to {table['date'].max():%Y-%m}")
    print("Mean absolute error in percentage points (lower is better):")
    # The models are trained again for every month, which takes about a minute one by one.
    scores = score_table(table, jobs=len(HORIZONS))
    print(scores.round(2).to_string())
    print("Error compared with the best baseline, in % (above 0: the model is better):")
    print(improvements(scores).round(0).to_string())


if __name__ == "__main__":
    main()
