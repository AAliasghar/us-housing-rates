"""Tests for pipeline.fhfa. They use lines copied from FHFA's file and need no internet."""

import pandas as pd
import pytest

from pipeline.fhfa import read_prices


def test_a_dash_is_a_missing_price_and_not_a_number():
    table = read_prices('"Abilene, TX",10180,1985,3,-,-\n"Yuma, AZ",49740,2026,3,351.18,( 7.72)\n')

    assert table.iloc[1].tolist() == ["49740", "Yuma, AZ", 2026, 3, 351.18]
    assert pd.isna(table["price_index"][0])


def test_a_file_in_another_format_stops_the_run():
    with pytest.raises(ValueError, match="6 fields"):
        read_prices("<html>Not found</html>")
