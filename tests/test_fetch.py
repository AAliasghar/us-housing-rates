"""Tests for fred_url, api_key, download_text and fetch_series. No test uses the internet."""

import io
import json
import urllib.error
from datetime import date

import pandas as pd
import pytest

from pipeline import fred
from pipeline.fred import FredError, api_key, download_text, fetch_series, fred_url

API = "https://api.stlouisfed.org/fred/series/observations"
ANSWER = json.dumps({"observations": [{"date": "2026-10-29", "value": "7.20"}, {"date": "2026-11-05", "value": "7.18"}]})


def test_the_address_for_a_series_is_the_fred_api():
    assert fred_url("MORTGAGE30US") == f"{API}?series_id=MORTGAGE30US&file_type=json"


@pytest.mark.parametrize(
    "series_id",
    [
        "",  # nothing at all
        "MORTGAGE 30US",  # a space
        "MORTGAGE30US&api_key=stolen",  # extra text that would change the address
    ],
)
def test_a_series_name_with_odd_characters_is_refused(series_id):
    with pytest.raises(ValueError, match="series name"):
        fred_url(series_id)


def test_fred_url_with_a_start_date_asks_for_that_date_onwards():
    url = fred_url("MORTGAGE30US", start=date(2026, 9, 1))

    assert url == f"{API}?series_id=MORTGAGE30US&file_type=json&observation_start=2026-09-01"


def test_fred_url_accepts_a_pandas_timestamp_as_start():
    assert fred_url("MORTGAGE30US", start=pd.Timestamp("2026-09-01")).endswith("&observation_start=2026-09-01")


def test_a_start_date_as_text_is_refused():
    # Text is not checked, so "2026-9-1" or "tomorrow" would reach FRED unnoticed.
    with pytest.raises(TypeError, match="date"):
        fred_url("MORTGAGE30US", start="2026-09-01")


def test_fetch_series_downloads_the_right_address_and_returns_a_clean_table():
    # A fake download that records each address it is given.
    asked_for = []

    def fake_download(url):
        asked_for.append(url)
        return ANSWER

    table = fetch_series("MORTGAGE30US", start=date(2026, 9, 1), download=fake_download)

    assert asked_for == [f"{API}?series_id=MORTGAGE30US&file_type=json&observation_start=2026-09-01"]
    assert table["value"].tolist() == [7.20, 7.18]


def test_a_bad_series_name_is_refused_before_anything_is_downloaded():
    asked_for = []

    def fake_download(url):
        asked_for.append(url)
        return ANSWER

    with pytest.raises(ValueError, match="series name"):
        fetch_series("MORTGAGE 30US", download=fake_download)

    # Nothing was downloaded: no time wasted, and no strange address sent to FRED.
    assert asked_for == []


def test_the_key_comes_from_the_environment_first(tmp_path):
    assert api_key(environ={"FRED_API_KEY": "from-environment"}, env_file=tmp_path / ".env") == "from-environment"


def test_without_the_variable_the_key_comes_from_the_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("FRED_API_KEY=from-file\n")

    assert api_key(environ={}, env_file=env_file) == "from-file"


def test_no_key_anywhere_stops_with_a_clear_error(tmp_path):
    with pytest.raises(FredError, match="No FRED API key"):
        api_key(environ={}, env_file=tmp_path / ".env")


def test_the_key_is_added_only_to_the_request_sent(monkeypatch):
    sent = []

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(url, timeout):
        sent.append(url)
        return FakeResponse(ANSWER.encode())

    monkeypatch.setattr(fred.urllib.request, "urlopen", fake_urlopen)

    assert download_text(f"{API}?series_id=MORTGAGE30US&file_type=json", key="secret") == ANSWER
    assert sent == [f"{API}?series_id=MORTGAGE30US&file_type=json&api_key=secret"]


def test_a_refusal_shows_freds_reason_but_never_the_key(monkeypatch):
    body = json.dumps({"error_code": 400, "error_message": "Bad Request. The series does not exist."})

    def fake_urlopen(url, timeout):
        raise urllib.error.HTTPError(url, 400, "Bad Request", {}, io.BytesIO(body.encode()))

    monkeypatch.setattr(fred.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(FredError) as caught:
        download_text(f"{API}?series_id=NOSUCHSERIES&file_type=json", key="secret")

    message = str(caught.value)
    assert "The series does not exist" in message
    assert "secret" not in message
    # Nothing chained either: the original error holds the address with the key.
    assert caught.value.__cause__ is None and caught.value.__suppress_context__
