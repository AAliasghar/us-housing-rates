"""Tests for read_series. Inputs are small hand-written FRED files with made-up numbers."""

import pandas as pd
import pytest

from pipeline.fred import read_series


def test_normal_rows_give_the_right_dates_and_numbers():
    csv_text = "observation_date,MORTGAGE30US\n2026-10-29,7.20\n2026-11-05,7.18\n"

    table = read_series(csv_text)

    # The same two column names for every series, real dates and real numbers.
    assert list(table.columns) == ["date", "value"]
    assert table["date"].tolist() == [pd.Timestamp("2026-10-29"), pd.Timestamp("2026-11-05")]
    assert table["value"].tolist() == [7.20, 7.18]


def test_a_blank_value_stays_empty_and_its_row_is_kept():
    # Real case: UNRATE and CPIAUCSL are blank for 2025-10-01 on FRED.
    csv_text = "observation_date,UNRATE\n2025-09-01,4.0\n2025-10-01,\n2025-11-01,5.0\n"

    table = read_series(csv_text)

    # A missing month must not disappear, and must not turn into 0%, which would look like real data.
    assert len(table) == 3
    assert pd.isna(table["value"][1])


@pytest.mark.parametrize(
    "csv_text",
    [
        '<html lang="en">\n<body>Sorry, not found, try again</body>\n</html>\n',  # a web page instead of data, such as an error page
        "date,UNRATE\n2025-09-01,4.0\n",  # the wrong first column
        "observation_date,UNRATE,EXTRA\n2025-09-01,4.0,1.0\n",  # too many columns
        "",  # nothing at all
    ],
)
def test_text_that_is_not_a_fred_file_stops_with_a_clear_error(csv_text):
    # match makes sure it is our error message, not some other ValueError.
    with pytest.raises(ValueError, match="Not a FRED file"):
        read_series(csv_text)


def test_a_value_that_is_not_a_number_stops_with_an_error():
    csv_text = "observation_date,UNRATE\n2025-09-01,abc\n"

    # It must not quietly become an empty value: nobody would ever notice the bad data.
    with pytest.raises(ValueError):
        read_series(csv_text)
