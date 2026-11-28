"""Download series from FRED (Federal Reserve Economic Data) and read them into tables.

A FRED CSV file has a date column and one value column; a blank value means FRED has
no number for that date:

    observation_date,UNRATE
    2025-09-01,4.4
    2025-10-01,
    2025-11-01,4.5
"""

import io
import urllib.request
from datetime import date

import pandas as pd

FRED_DATE_COLUMN = "observation_date"
FRED_CSV_ADDRESS = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="


def read_series(csv_text: str) -> pd.DataFrame:
    """Turn the text of a FRED CSV file into a table with the columns date and value.

    Blank values become NaN. Raises ValueError when the text is not a FRED file (for
    example an error page) or a value is not a number: bad data stops the run instead
    of turning quietly into NaN.
    """
    all_lines = csv_text.split("\n")
    first_line = all_lines[0].strip()
    column_names = first_line.split(",")

    has_two_columns = len(column_names) == 2
    first_column_is_correct = column_names[0] == FRED_DATE_COLUMN

    if not has_two_columns or not first_column_is_correct:
        raise ValueError("Not a FRED file. The first line was: " + first_line)

    text_as_a_file = io.StringIO(csv_text)
    table = pd.read_csv(text_as_a_file)

    series_name = column_names[1]
    new_names = {FRED_DATE_COLUMN: "date", series_name: "value"}
    table = table.rename(columns=new_names)

    table["date"] = pd.to_datetime(table["date"])
    table["value"] = pd.to_numeric(table["value"])
    return table


def fred_url(series_id: str, start: date | None = None) -> str:
    """Return the CSV address of one FRED series, optionally from `start` onwards.

    Raises ValueError for a series name that is not plain letters and digits, and
    TypeError when `start` is not a date (a pandas Timestamp is accepted).
    """
    # Plain letters and digits only: anything else could change the address.
    if not (series_id.isascii() and series_id.isalnum()):
        raise ValueError("Not a valid FRED series name: '" + series_id + "'")

    url = FRED_CSV_ADDRESS + series_id
    if start is None:
        return url

    # Text is refused because nothing checks it before it reaches FRED.
    if not isinstance(start, date):
        raise TypeError(f"start must be a date, got {type(start).__name__}")
    # strftime, not isoformat: a Timestamp's isoformat adds a time of day, which FRED does not accept.
    return f"{url}&cosd={start.strftime('%Y-%m-%d')}"


def download_text(url: str) -> str:
    """Download the text at `url`. HTTP errors are raised, so a failed download stops the run.

    The only function here that uses the network; tests replace it.
    """
    # Python's default User-Agent on purpose: with a custom one, FRED did not answer
    # and the request timed out.
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read().decode("utf-8")


def fetch_series(series_id: str, start: date | None = None, download=download_text) -> pd.DataFrame:
    """Download one FRED series, optionally from `start` onwards, as a (date, value) table.

    `download` is replaceable so that tests run without the internet.
    """
    # The address is built and checked first, so a bad name or start never reaches the network.
    url = fred_url(series_id, start=start)
    return read_series(download(url))
