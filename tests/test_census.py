"""Tests for pipeline.census. They use lines copied from the Census files and need no internet."""

import pandas as pd
import pytest

from pipeline.census import clean_name, fetch_estimates, is_district, is_metro, names_address, place_code, read_names, read_number, read_table

NAMES = (
    "FILEID|GEO_ID|NAME\n"
    "ACSSF|0400000US48|Texas\n"
    "ACSSF|310M700US10180|Abilene, TX Metro Area\n"
    "ACSSF|314M700US1446014454|Boston, MA Metro Division; Boston-Cambridge-Newton, MA-NH Metro Area\n"
    "ACSSF|795P200US1703154|Chicago City (North)--Lake View & Lincoln Park PUMA; Illinois\n"
)


def census_table(code):
    return (
        f"GEO_ID|{code}_E001|{code}_M001\n"
        "0400000US48|300000|1000\n"
        "310M700US10180|218400|16177\n"
        "314M700US1446014454|707500|10471\n"
        "795P200US1703154|647500|46220\n"
    )


def test_only_metro_areas_and_divisions_are_kept():
    assert is_metro("310M700US10180")
    assert is_metro("314M700US1446014454")
    assert not is_metro("0400000US48")
    assert not is_metro("312M700US310800651182")  # a city inside a metro area
    assert not is_metro("795P200US1703154")
    assert is_district("795P200US1703154")
    assert not is_district("310M700US10180")


@pytest.mark.parametrize("geo_id, code", [
    ("310M700US10180", "10180"),
    ("314M700US1446014454", "14454"),
    ("795P200US1703154", "1703154"),
])
def test_a_metro_area_has_five_digits_and_a_district_seven(geo_id, code):
    assert place_code(geo_id) == code


@pytest.mark.parametrize("census, short", [
    ("Abilene, TX Metro Area", "Abilene, TX"),
    ("Boston, MA Metro Division; Boston-Cambridge-Newton, MA-NH Metro Area", "Boston, MA (MSAD)"),
    ("Chicago City (North)--Lake View & Lincoln Park PUMA; Illinois", "Chicago City (North)--Lake View & Lincoln Park"),
])
def test_names_are_written_like_fhfa_writes_them(census, short):
    assert clean_name(census) == short


@pytest.mark.parametrize("text, number", [("218400", 218400), ("-666666666", None), ("-333333333", None), ("", None)])
def test_negative_codes_are_missing_values(text, number):
    assert read_number(text) == number


def test_a_table_becomes_one_row_per_metro_area():
    table = read_table(census_table("B25077"), "home_value", 2025, read_names(NAMES))

    assert table.values.tolist() == [
        ["10180", "Abilene, TX", 2025, "home_value", 218400, 16177],
        ["14454", "Boston, MA (MSAD)", 2025, "home_value", 707500, 10471],
    ]


@pytest.mark.parametrize("text", ["", "<html>Not found</html>", census_table("B19013")])
def test_another_table_or_an_error_page_stops_the_run(text):
    with pytest.raises(ValueError, match="Not Census table B25077"):
        read_table(text, "home_value", 2025, read_names(NAMES))


def test_fetch_downloads_each_file_once_and_returns_metro_areas_and_districts():
    downloads = []

    def download(url):
        downloads.append(url)
        if url == names_address(2025):
            return NAMES
        return census_table(url.split("-")[-1].removesuffix(".dat").upper())

    metros, districts = fetch_estimates(2025, download)

    assert len(downloads) == len(set(downloads)) == 4
    assert len(metros) == 6
    assert set(districts["code"]) == {"1703154"}
    for table in [metros, districts]:
        assert set(table["measure"]) == {"home_value", "household_income", "rent"}
        assert not pd.isna(table["estimate"]).any()
