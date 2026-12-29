"""Tests for pipeline.fhfa. They use lines copied from FHFA's file and need no internet."""

import pandas as pd
import pytest

from pipeline.fhfa import PRICES_ADDRESS, fetch_prices, read_prices

FILE = '"Abilene, TX",10180,1985,3,-,-\n"Yuma, AZ",49740,2026,3,351.18,( 7.72)\n'


def test_each_line_becomes_one_row():
    table = read_prices(FILE)

    assert list(table.columns) == ["metro_code", "metro_name", "year", "quarter", "price_index"]
    assert table.iloc[1].tolist() == ["49740", "Yuma, AZ", 2026, 3, 351.18]


def test_a_dash_is_a_missing_value():
    assert pd.isna(read_prices(FILE)["price_index"][0])


@pytest.mark.parametrize("text", ["<html>Not found</html>", '"Yuma, AZ",49740,2026,3,351.18'])
def test_a_file_in_another_format_stops_the_run(text):
    with pytest.raises(ValueError, match="6 fields"):
        read_prices(text)


def test_fetch_reads_what_the_download_returns():
    asked = []

    def download(url):
        asked.append(url)
        return FILE

    assert len(fetch_prices(download)) == 2
    assert asked == [PRICES_ADDRESS]
