"""Integration tests for the watermark and the upsert. They need Postgres: docker compose up -d."""

from datetime import date
from decimal import Decimal

import pandas as pd
import pytest

from pipeline.db import create_tables
from pipeline.load import load_all, load_series, read_watermark, upsert

pytestmark = pytest.mark.integration

LONG_AGO = "2000-01-01 00:00+00"


@pytest.fixture
def raw(db):
    create_tables(db)
    return db


def table(rows):
    frame = pd.DataFrame(rows, columns=["date", "value"])
    frame["date"] = pd.to_datetime(frame["date"])
    frame["value"] = pd.to_numeric(frame["value"])
    return frame


def stored(conn, series_id):
    return conn.execute(
        "SELECT date, value FROM raw.fred_observations WHERE series_id = %s ORDER BY date", (series_id,)
    ).fetchall()


def make_old(conn, series_id):
    """Backdate loaded_at: now() stays the same inside one transaction, so a change would not show."""
    conn.execute("UPDATE raw.fred_observations SET loaded_at = %s WHERE series_id = %s", (LONG_AGO, series_id))


def count_old(conn, series_id):
    query = "SELECT count(*) FROM raw.fred_observations WHERE series_id = %s AND loaded_at = %s"
    return conn.execute(query, (series_id, LONG_AGO)).fetchone()[0]


def test_a_series_without_rows_has_no_watermark(raw):
    assert read_watermark(raw, "TEST") is None


def test_the_watermark_is_the_newest_date_of_that_series_only(raw):
    upsert(raw, "TEST", table([("2026-11-05", 7.18), ("2026-11-12", 7.20)]))
    upsert(raw, "OTHER", table([("2026-11-19", 1.0)]))

    assert read_watermark(raw, "TEST") == date(2026, 11, 12)


def test_new_rows_are_inserted(raw):
    changed = upsert(raw, "TEST", table([("2026-11-05", 7.18), ("2026-11-12", 7.20)]))

    assert changed == 2
    assert stored(raw, "TEST") == [(date(2026, 11, 5), Decimal("7.18")), (date(2026, 11, 12), Decimal("7.2"))]


def test_a_blank_value_is_stored_as_null_not_as_nan(raw):
    upsert(raw, "TEST", table([("2025-10-01", None)]))

    assert stored(raw, "TEST") == [(date(2025, 10, 1), None)]


def test_a_rerun_with_the_same_data_changes_nothing(raw):
    rows = table([("2026-11-05", 7.18), ("2026-11-12", None)])
    upsert(raw, "TEST", rows)
    make_old(raw, "TEST")

    assert upsert(raw, "TEST", rows) == 0
    assert count_old(raw, "TEST") == 2


def test_only_a_revised_value_is_updated(raw):
    upsert(raw, "TEST", table([("2026-07-01", 443.21), ("2026-08-01", 444.00)]))
    make_old(raw, "TEST")

    changed = upsert(raw, "TEST", table([("2026-07-01", 443.21), ("2026-08-01", 444.61)]))

    assert changed == 1
    assert stored(raw, "TEST")[1] == (date(2026, 8, 1), Decimal("444.61"))
    assert count_old(raw, "TEST") == 1


def test_a_blank_that_gets_a_value_later_is_updated(raw):
    upsert(raw, "TEST", table([("2025-10-01", None)]))

    assert upsert(raw, "TEST", table([("2025-10-01", 4.4)])) == 1
    assert stored(raw, "TEST") == [(date(2025, 10, 1), Decimal("4.4"))]


def test_an_empty_download_changes_nothing(raw):
    assert upsert(raw, "TEST", table([])) == 0


def recording_fetch(tables):
    """A fake fetch_series that records each call and, like FRED, returns only dates from `start` on."""
    calls = []

    def fetch(series_id, start=None):
        calls.append((series_id, start))
        rows = tables[series_id]
        return rows if start is None else rows[rows["date"] >= pd.Timestamp(start)]

    return fetch, calls


def test_the_first_load_of_a_series_downloads_everything(raw):
    fetch, calls = recording_fetch({"TEST": table([("2026-10-01", 1.0), ("2026-11-01", 2.0)])})

    assert load_series(raw, "TEST", fetch=fetch) == 2
    assert calls == [("TEST", None)]


def test_the_next_load_starts_12_months_before_the_watermark(raw):
    fetch, calls = recording_fetch({"TEST": table([("2026-10-01", 1.0), ("2026-11-01", 2.0)])})
    load_series(raw, "TEST", fetch=fetch)

    assert load_series(raw, "TEST", fetch=fetch) == 0
    assert calls[1] == ("TEST", date(2025, 11, 1))


def test_load_all_loads_every_series_and_reports_the_changes(raw):
    fetch, _ = recording_fetch({
        "A": table([("2026-11-01", 1.0)]),
        "B": table([("2026-11-01", 2.0), ("2026-12-01", 3.0)]),
    })

    assert load_all(raw, series_ids=["A", "B"], fetch=fetch) == {"A": 1, "B": 2}


def test_a_full_refresh_downloads_everything_again(raw):
    fetch, calls = recording_fetch({"TEST": table([("2026-10-01", 1.0), ("2026-11-01", 2.0)])})
    load_series(raw, "TEST", fetch=fetch)

    assert load_series(raw, "TEST", fetch=fetch, full_refresh=True) == 0
    assert calls[1] == ("TEST", None)


def test_only_a_full_refresh_fixes_a_revision_older_than_the_lookback(raw):
    first = {"TEST": table([("2020-01-01", 1.0), ("2026-11-01", 2.0)])}
    revised = {"TEST": table([("2020-01-01", 1.5), ("2026-11-01", 2.0)])}
    load_series(raw, "TEST", fetch=recording_fetch(first)[0])

    # 2020 is years before the watermark minus 12 months, so a normal run never sees the revision.
    assert load_series(raw, "TEST", fetch=recording_fetch(revised)[0]) == 0
    assert stored(raw, "TEST")[0] == (date(2020, 1, 1), Decimal("1.0"))

    assert load_series(raw, "TEST", fetch=recording_fetch(revised)[0], full_refresh=True) == 1
    assert stored(raw, "TEST")[0] == (date(2020, 1, 1), Decimal("1.5"))


def test_load_all_passes_the_full_refresh_to_every_series(raw):
    fetch, calls = recording_fetch({"A": table([("2026-11-01", 1.0)]), "B": table([("2026-11-01", 2.0)])})
    load_all(raw, series_ids=["A", "B"], fetch=fetch)

    load_all(raw, series_ids=["A", "B"], fetch=fetch, full_refresh=True)
    assert calls[2:] == [("A", None), ("B", None)]
