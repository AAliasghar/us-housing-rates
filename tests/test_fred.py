"""Tests for read_series. Inputs are small hand-written FRED API answers with made-up numbers."""

import json

import pandas as pd
import pytest

from pipeline.fred import read_series


def fred_answer(*rows):
    """A FRED API answer in JSON for the given (date, value) pairs."""
    return json.dumps({"observations": [{"date": day, "value": value} for day, value in rows]})


def test_normal_rows_give_the_right_dates_and_numbers():
    table = read_series(fred_answer(("2026-10-29", "7.20"), ("2026-11-05", "7.18")))

    # The same two column names for every series, real dates and real numbers.
    assert list(table.columns) == ["date", "value"]
    assert table["date"].tolist() == [pd.Timestamp("2026-10-29"), pd.Timestamp("2026-11-05")]
    assert table["value"].tolist() == [7.20, 7.18]


def test_a_missing_value_stays_empty_and_its_row_is_kept():
    # FRED marks a missing value with "."; real case: UNRATE for 2025-10-01.
    table = read_series(fred_answer(("2025-09-01", "4.0"), ("2025-10-01", "."), ("2025-11-01", "5.0")))

    # A missing month must not disappear, and must not turn into 0%, which would look like real data.
    assert len(table) == 3
    assert pd.isna(table["value"][1])


def test_an_answer_with_no_observations_gives_an_empty_table():
    # Normal after a load: nothing new since the start date.
    table = read_series(fred_answer())

    assert list(table.columns) == ["date", "value"]
    assert len(table) == 0
    assert table["value"].dtype == float


@pytest.mark.parametrize(
    "text",
    [
        '<html lang="en">\n<body>Access Denied</body>\n</html>\n',  # a web page instead of data
        '{"error_code": 400, "error_message": "Bad Request."}',  # JSON, but not observations
        "",  # nothing at all
    ],
)
def test_text_that_is_not_a_fred_answer_stops_with_a_clear_error(text):
    # match makes sure it is our error message, not some other ValueError.
    with pytest.raises(ValueError, match="Not a FRED answer"):
        read_series(text)


def test_a_value_that_is_not_a_number_stops_with_an_error():
    # It must not quietly become an empty value: nobody would ever notice the bad data.
    with pytest.raises(ValueError):
        read_series(fred_answer(("2025-09-01", "abc")))
