"""Tests for pipeline.export_metro: the data file of the page."""

import json
from decimal import Decimal

import pytest

from pipeline.export_metro import COLUMNS, DISTRICT_COLUMNS, build_district_data, build_page_data, write_districts, write_page_data


def row(code="10180", name="Abilene, TX", quarter=3, rent=Decimal("1230")):
    values = [
        code, name, 2025, 2026, quarter, Decimal("1.12054321"), Decimal("244724"),
        Decimal("218400"), Decimal("16177"), Decimal("73459"), Decimal("4083"), rent, Decimal("66"),
    ]
    return dict(zip(COLUMNS, values))


def test_the_period_is_written_once():
    data = build_page_data([row(), row(code="10420", name="Akron, OH")])

    assert (data["survey_year"], data["price_year"], data["price_quarter"]) == (2025, 2026, 3)
    assert [metro["code"] for metro in data["metros"]] == ["10180", "10420"]
    assert "price_year" not in data["metros"][0]


def test_numbers_are_plain_and_a_blank_stays_blank():
    metro = build_page_data([row(rent=None)])["metros"][0]

    assert metro["home_price"] == 244724
    assert metro["price_growth"] == 1.1205
    assert metro["rent"] is None


def test_different_quarters_stop_the_export():
    with pytest.raises(ValueError, match="different periods"):
        build_page_data([row(), row(code="10420", quarter=2)])


def test_no_rows_stop_the_export():
    with pytest.raises(ValueError, match="empty"):
        build_page_data([])


def test_the_file_is_valid_json_with_one_metro_area_per_line(tmp_path):
    data = build_page_data([row(), row(code="10420", name="Akron, OH")])
    target = tmp_path / "data" / "metros.json"

    write_page_data(data, target)

    text = target.read_text(encoding="utf-8")
    assert json.loads(text) == data
    assert sum('"code"' in line for line in text.splitlines()) == 2


def district(code="1703154", year=2025):
    values = [code, "16984", "Chicago City (North)", year, Decimal("647500"), Decimal("46220"), Decimal("119701"), None]
    return dict(zip(DISTRICT_COLUMNS, values))


def test_a_district_names_its_metro_area(tmp_path):
    districts = build_district_data([district(), district(code="1703155")], survey_year=2025)
    target = tmp_path / "districts.json"

    write_districts(districts, target)

    assert json.loads(target.read_text(encoding="utf-8")) == districts
    assert districts[0] == {
        "code": "1703154", "metro": "16984", "name": "Chicago City (North)",
        "home_value": 647500, "home_value_margin": 46220, "household_income": 119701, "household_income_margin": None,
    }


@pytest.mark.parametrize("rows", [[], [district(year=2024)], [district(), district(year=2024)]])
def test_districts_from_another_survey_stop_the_export(rows):
    with pytest.raises(ValueError, match="The districts are from"):
        build_district_data(rows, survey_year=2025)
