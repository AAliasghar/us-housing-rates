"""Download house prices per metro area from the Federal Housing Finance Agency (FHFA).

The file is public domain and needs no key. It has no header line; a "-" means FHFA had too
few sales in that quarter:

    "Abilene, TX",10180,1985,3,-,-
    "Yuma, AZ",49740,2026,3,351.18,( 7.72)

The columns are name, code, year, quarter, index and its standard error (not used here).
The values are an index, not dollars: only their changes mean something.
"""

import csv
import io
import urllib.request

import pandas as pd

PRICES_ADDRESS = "https://www.fhfa.gov/hpi/download/quarterly_datasets/hpi_at_metro.csv"
MISSING_VALUE = "-"
COLUMNS = ["metro_code", "metro_name", "year", "quarter", "price_index"]


def download_text(url: str) -> str:
    """Download the text at `url`. The only function here that uses the network."""
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read().decode("utf-8")


def read_prices(csv_text: str) -> pd.DataFrame:
    """Turn FHFA's file into a table with one row per metro area and quarter.

    Raises ValueError when a line does not have six fields, so an error page or a changed
    file stops the run instead of loading something wrong.
    """
    rows = []
    for line in csv.reader(io.StringIO(csv_text)):
        if len(line) != 6:
            raise ValueError(f"Not the FHFA metro file. This line does not have 6 fields: {line}")
        name, code, year, quarter, index, _standard_error = line
        price_index = None if index == MISSING_VALUE else float(index)
        rows.append((code, name, int(year), int(quarter), price_index))
    return pd.DataFrame(rows, columns=COLUMNS)


def fetch_prices(download=download_text) -> pd.DataFrame:
    """Download the house price index of every metro area. `download` is replaceable for tests."""
    return read_prices(download(PRICES_ADDRESS))
