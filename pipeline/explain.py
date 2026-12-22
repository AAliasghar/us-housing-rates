"""Show with SHAP how the gradient boosting model reaches its forecasts.

SHAP splits a forecast into one contribution per input, in percentage points. It describes
what the model does, not what causes house prices to move.

    python -m pipeline.explain
"""

import pandas as pd
import shap

from pipeline.change import change_ahead
from pipeline.db import connect
from pipeline.forecast import load_joined
from pipeline.models import fit, new_boosting

HORIZON = 12
# The month with the largest miss of the same_as_last baseline at 12 months ahead.
EXAMPLE_MONTH = pd.Timestamp("2022-04-01")


def explain_forecast(known: pd.DataFrame, past_changes: pd.Series) -> pd.Series:
    """Split the forecast for the latest month: the average forecast, then each input's push.

    The parts add up to the forecast that gradient_boosting gives for the same data.
    """
    model, examples, latest = fit(new_boosting(), known, past_changes)
    explainer = shap.TreeExplainer(model)
    parts = pd.Series(explainer.shap_values(latest)[0], index=examples.columns)
    return pd.concat([pd.Series({"average": float(explainer.expected_value.item())}), parts])


def average_push(known: pd.DataFrame, past_changes: pd.Series) -> pd.Series:
    """Return how far each input moves the forecast on average, up or down, largest first."""
    model, examples, _ = fit(new_boosting(), known, past_changes)
    pushes = pd.DataFrame(shap.TreeExplainer(model).shap_values(examples), columns=examples.columns)
    return pushes.abs().mean().sort_values(ascending=False)


def main() -> None:
    with connect() as conn:
        table = load_joined(conn)
    changes = change_ahead(table["house_prices"], HORIZON)

    print(f"Average push per input, {HORIZON} months ahead, in percentage points:")
    print(average_push(table, changes.iloc[:-HORIZON]).round(2).to_string())

    row = table.index[table["date"] == EXAMPLE_MONTH][0]
    # Only the changes that had finished by the example month, as in walk_forward.
    parts = explain_forecast(table.iloc[: row + 1], changes.iloc[: row - HORIZON + 1])
    print(f"\nThe forecast made in {EXAMPLE_MONTH:%Y-%m}, part by part:")
    print(parts.round(1).to_string())
    print(f"forecast {parts.sum():.1f} %, really happened {changes.iloc[row]:.1f} %")


if __name__ == "__main__":
    main()
