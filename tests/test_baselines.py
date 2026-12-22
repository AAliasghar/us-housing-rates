"""Tests for the two baseline forecasts."""

import pandas as pd
import pytest

from pipeline.baselines import same_as_last, usual_change

KNOWN = pd.DataFrame({"house_prices": [100.0]})


def test_usual_change_is_the_average_of_the_past_changes():
    assert usual_change(KNOWN, pd.Series([2.0, 4.0, 9.0])) == pytest.approx(5.0)


def test_same_as_last_repeats_the_latest_finished_change():
    assert same_as_last(KNOWN, pd.Series([2.0, 4.0, 9.0])) == 9.0
