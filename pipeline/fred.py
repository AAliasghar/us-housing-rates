"""Download series from FRED (Federal Reserve Economic Data) and read them into tables.

Data comes from the official FRED API, which needs a free API key
(https://fred.stlouisfed.org/docs/api/api_key.html). The keyless CSV download this project
used before is refused since December 2026 (HTTP 403).

The API answers in JSON; a value of "." means FRED has no number for that date:

    {"observations": [
        {"date": "2025-09-01", "value": "4.4"},
        {"date": "2025-10-01", "value": "."},
        {"date": "2025-11-01", "value": "4.5"}]}
"""

import json
import os
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

from pipeline.env import read_env_file

FRED_API_ADDRESS = "https://api.stlouisfed.org/fred/series/observations"
MISSING_VALUE = "."
KEY_NAME = "FRED_API_KEY"
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class FredError(RuntimeError):
    """FRED refused a request, or no API key is configured."""


def read_series(json_text: str) -> pd.DataFrame:
    """Turn a FRED API answer into a table with the columns date and value.

    Missing values become NaN. Raises ValueError when the text is not a FRED answer (for
    example an error page) or a value is not a number: bad data stops the run instead
    of turning quietly into NaN.
    """
    try:
        observations = json.loads(json_text)["observations"]
    except (json.JSONDecodeError, KeyError, TypeError):
        raise ValueError("Not a FRED answer. It began with: " + json_text[:80]) from None

    values = [None if row["value"] == MISSING_VALUE else row["value"] for row in observations]
    return pd.DataFrame(
        {
            "date": pd.to_datetime([row["date"] for row in observations]),
            # astype(float): an empty answer would otherwise give whole numbers.
            "value": pd.to_numeric(pd.Series(values, dtype=object)).astype(float),
        }
    )


def fred_url(series_id: str, start: date | None = None) -> str:
    """Return the API address of one FRED series, optionally from `start` onwards.

    The API key is not part of it: download_text adds the key only when it sends the
    request, so addresses can be logged and tested without exposing the key.
    Raises ValueError for a series name that is not plain letters and digits, and
    TypeError when `start` is not a date (a pandas Timestamp is accepted).
    """
    # Plain letters and digits only: anything else could change the address.
    if not (series_id.isascii() and series_id.isalnum()):
        raise ValueError("Not a valid FRED series name: '" + series_id + "'")
    url = f"{FRED_API_ADDRESS}?series_id={series_id}&file_type=json"
    if start is None:
        return url
    # Text is refused because nothing checks it before it reaches FRED.
    if not isinstance(start, date):
        raise TypeError(f"start must be a date, got {type(start).__name__}")
    # strftime, not isoformat: a Timestamp's isoformat adds a time of day, which FRED does not accept.
    return f"{url}&observation_start={start.strftime('%Y-%m-%d')}"


def api_key(environ=os.environ, env_file: Path = ENV_FILE) -> str:
    """Return the FRED API key: the environment variable first, then the project's .env file.

    Airflow and CI set the variable; on a developer machine the .env file (ignored by Git)
    is enough. Raises FredError when neither has a key.
    """
    key = environ.get(KEY_NAME, "").strip()
    if not key and env_file.is_file():
        key = read_env_file(env_file).get(KEY_NAME, "").strip()
    if not key:
        raise FredError(
            f"No FRED API key. Get a free one at https://fred.stlouisfed.org/docs/api/api_key.html "
            f"and put the line {KEY_NAME}=<your key> in {env_file}."
        )
    return key


def download_text(url: str, key: str | None = None) -> str:
    """Download the text at `url`, adding the API key. A refused request raises FredError.

    The only function here that uses the network; tests replace it. Error messages carry
    `url` without the key, so the key never reaches a log.
    """
    full_url = f"{url}&api_key={key or api_key()}"
    try:
        # Python's default User-Agent on purpose: with a custom one, FRED did not answer.
        with urllib.request.urlopen(full_url, timeout=30) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        # FRED explains a refusal in its JSON body ("Bad Request. The series does not exist.").
        # from None: the original error holds the address with the key.
        raise FredError(f"FRED refused {url}: HTTP {error.code}. {_fred_message(error)}") from None


def _fred_message(error: urllib.error.HTTPError) -> str:
    """Return FRED's own explanation from an error answer, or an empty string."""
    try:
        return json.loads(error.read().decode("utf-8")).get("error_message", "")
    except (ValueError, AttributeError, OSError):
        return ""


def fetch_series(series_id: str, start: date | None = None, download=download_text) -> pd.DataFrame:
    """Download one FRED series, optionally from `start` onwards, as a (date, value) table.

    `download` is replaceable so that tests run without the internet.
    """
    # The address is built and checked first, so a bad name or start never reaches the network.
    url = fred_url(series_id, start=start)
    return read_series(download(url))
