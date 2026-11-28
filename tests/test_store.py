"""Tests for save_table and load_table. pytest's tmp_path keeps them away from the real data/ folder."""

import pandas as pd

from pipeline.store import load_table, save_table


def joined_table():
    """A small table like the one join_series returns. The numbers are made up."""
    table = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-07-01", "2026-08-01"]),
            "house_prices": [443.21, 444.61],
            "mortgage_rate": [6.542, None],
        }
    )
    return table


def test_a_saved_table_loads_back_exactly_the_same(tmp_path):
    path = tmp_path / "joined.csv"

    save_table(joined_table(), path)
    loaded = load_table(path)

    pd.testing.assert_frame_equal(loaded, joined_table())


def test_missing_folders_are_created(tmp_path):
    path = tmp_path / "data" / "processed" / "joined.csv"

    save_table(joined_table(), path)

    assert path.exists()


def test_dates_come_back_as_real_dates(tmp_path):
    # A CSV file only stores text, so without care "2026-07-01" would come back as text.
    path = tmp_path / "joined.csv"

    save_table(joined_table(), path)
    loaded = load_table(path)

    assert loaded["date"][0] == pd.Timestamp("2026-07-01")


def test_the_file_has_no_row_numbers(tmp_path):
    path = tmp_path / "joined.csv"

    save_table(joined_table(), path)

    first_line = path.read_text().splitlines()[0]
    assert first_line == "date,house_prices,mortgage_rate"
