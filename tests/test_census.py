"""Tests for pipeline.census. They use lines copied from the Census files and need no internet."""

import pandas as pd
import pytest

from pipeline.census import fetch_estimates, names_address, read_table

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
        "314M700US1446014454|707500|-333333333\n"
        "795P200US1703154|647500|46220\n"
    )


def test_metro_areas_and_districts_get_the_codes_and_names_that_fhfa_uses():
    """The names must match FHFA's letter by letter, or the metro area is lost in the join."""

    def download(url):
        return NAMES if url == names_address(2025) else census_table(url.split("-")[-1].removesuffix(".dat").upper())

    metros, districts = fetch_estimates(2025, download)

    assert metros[["code", "name"]].drop_duplicates().values.tolist() == [
        ["10180", "Abilene, TX"],
        ["14454", "Boston, MA (MSAD)"],
    ]
    assert districts[["code", "name"]].drop_duplicates().values.tolist() == [
        ["1703154", "Chicago City (North)--Lake View & Lincoln Park"],
    ]
    assert len(metros) == 6  # two areas with three measures each


def test_a_negative_code_is_a_missing_value():
    boston = read_table(census_table("B25077"), "home_value", 2025, {"314M700US1446014454": "Boston, MA (MSAD)"}).iloc[0]

    assert boston["estimate"] == 707500
    assert pd.isna(boston["margin_of_error"])


def test_another_table_stops_the_run():
    with pytest.raises(ValueError, match="Not Census table B25077"):
        read_table(census_table("B19013"), "home_value", 2025, {})
