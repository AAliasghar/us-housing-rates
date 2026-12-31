"""Download home values, incomes and rents from the US Census Bureau, per metro area and per district.

They come from the American Community Survey (ACS), 1-year estimates. The files are public
domain and need no key. Each table is one file: a place, the estimate, and its margin of error:

    GEO_ID|B25077_E001|B25077_M001
    310M700US10180|218400|16177

A second file gives the name of every place. Districts are Census's "Public Use Microdata Areas"
(PUMAs): parts of a state with about 100,000 people or more, for example the north of Chicago.
"""

import csv
import io

import pandas as pd

from pipeline.fhfa import download_text

# A new survey year appears every autumn. Moving to it is a one-line change.
ACS_YEAR = 2025

MEASURES = {
    "home_value": "B25077",  # median value of homes, as estimated by the owners who live in them
    "household_income": "B19013",  # median income of all households, before tax
    "rent": "B25064",  # median monthly rent, including utilities
}

# How the ids of metro areas begin. FHFA splits the largest areas into divisions (New York
# into four), and Census publishes those under ids of their own.
METRO_PREFIX = "310"
DIVISION_PREFIX = "314"
DISTRICT_PREFIX = "795"

COLUMNS = ["code", "name", "year", "measure", "estimate", "margin_of_error"]


def folder_address(year: int) -> str:
    """Return the address of the folder that holds one survey year."""
    return f"https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF"


def table_address(table: str, year: int) -> str:
    """Return the address of one table, for example B25077."""
    return f"{folder_address(year)}/data/1YRData/acsdt1y{year}-{table.lower()}.dat"


def names_address(year: int) -> str:
    """Return the address of the file with the name of every place."""
    return f"{folder_address(year)}/documentation/Geos{year}1YR.txt"


def is_metro(geo_id: str) -> bool:
    """Return True for a metro area or a metro division, False for a state, city and so on."""
    return geo_id.startswith((METRO_PREFIX, DIVISION_PREFIX))


def is_district(geo_id: str) -> bool:
    """Return True for a district (PUMA)."""
    return geo_id.startswith(DISTRICT_PREFIX)


def place_code(geo_id: str) -> str:
    """Return the code at the end of an id: five digits for a metro area, seven for a district.

    "310M700US10180"    ->  "10180"
    "795P200US1703154"  ->  "1703154"
    """
    return geo_id[-7:] if is_district(geo_id) else geo_id[-5:]


def clean_name(name: str) -> str:
    """Return a Census name the way FHFA writes it.

    "Abilene, TX Metro Area"  ->  "Abilene, TX"
    "Boston, MA Metro Division; Boston-Cambridge-Newton, MA-NH Metro Area"  ->  "Boston, MA (MSAD)"

    A district only loses the word PUMA and its state:

    "Chicago City (North)--Lake View & Lincoln Park PUMA; Illinois"
        ->  "Chicago City (North)--Lake View & Lincoln Park"
    """
    first = name.split(";")[0]
    first = first.replace(" Metro Division", " (MSAD)").removesuffix(" PUMA")
    return first.replace(" Metro Area", "").replace(" Micro Area", "")


def read_names(text: str, is_wanted=is_metro) -> dict[str, str]:
    """Return the name of every wanted place, keyed by its Census id."""
    places = csv.DictReader(io.StringIO(text), delimiter="|")
    return {place["GEO_ID"]: clean_name(place["NAME"]) for place in places if is_wanted(place["GEO_ID"])}


def read_number(text: str) -> float | None:
    """Return a published number, or None for a blank or one of Census's negative codes.

    Census writes codes such as -666666666 where it has no estimate. None of these measures can
    be negative, so every negative number is a code.
    """
    if text == "" or float(text) < 0:
        return None
    return float(text)


def read_table(text: str, measure: str, year: int, names: dict[str, str]) -> pd.DataFrame:
    """Turn one Census table into rows for the places in `names`."""
    lines = csv.reader(io.StringIO(text), delimiter="|")
    header = next(lines, [])
    expected = ["GEO_ID", f"{MEASURES[measure]}_E001", f"{MEASURES[measure]}_M001"]
    if header != expected:
        raise ValueError(f"Not Census table {MEASURES[measure]}. The first line is {header}")

    rows = [
        (place_code(geo_id), names[geo_id], year, measure, read_number(estimate), read_number(margin))
        for geo_id, estimate, margin in lines
        if geo_id in names
    ]
    return pd.DataFrame(rows, columns=COLUMNS)


def fetch_estimates(year: int = ACS_YEAR, download=download_text) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Download every measure once and return two tables: the metro areas and the districts.

    `download` is replaceable for tests.
    """
    names_file = download(names_address(year))
    texts = {measure: download(table_address(table, year)) for measure, table in MEASURES.items()}

    def combine(names: dict[str, str]) -> pd.DataFrame:
        return pd.concat([read_table(text, measure, year, names) for measure, text in texts.items()], ignore_index=True)

    return combine(read_names(names_file, is_metro)), combine(read_names(names_file, is_district))
