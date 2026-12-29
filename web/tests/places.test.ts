import assert from "node:assert/strict";
import { test } from "node:test";

import { districtPlace, findPlaces, metroPlace } from "../src/lib/places.ts";

const METROS = ["Austin-Round Rock-San Marcos, TX", "Boston, MA (MSAD)", "Dallas-Plano-Irving, TX (MSAD)", "San Antonio-New Braunfels, TX", "St. Louis, MO-IL"].map(
  (name) => ({ name }),
);
const find = (typed: string) => findPlaces(METROS, typed).map(({ name }) => name.split(/[-,]/)[0]);

test("names that start with the words come first", () => {
  assert.deepEqual(find("san"), ["San Antonio", "Austin"]);
});

test("any city of the area and the state can be found", () => {
  assert.deepEqual(find("plano"), ["Dallas"]);
  assert.deepEqual(find("tx"), ["Austin", "Dallas", "San Antonio"]);
  assert.deepEqual(find("il"), ["St. Louis"]);
});

test("capitals, dots and hyphens do not matter", () => {
  assert.deepEqual(find("ST LOUIS"), ["St. Louis"]);
  assert.deepEqual(find("round rock san"), ["Austin"]);
});

test("without words there are all areas, and nothing for unknown ones", () => {
  assert.equal(find("  ").length, METROS.length);
  assert.deepEqual(find("zzz"), []);
});

const NUMBERS = { home_value: 100_000, home_value_margin: 5_000, household_income: 50_000, household_income_margin: 6_000, home_price: 100_000, payment: 1_250, share: 30 };

test("a metro area opens its page, a district has none but shows how exact it is", () => {
  const metro = metroPlace({ ...NUMBERS, code: "14454", name: "Boston, MA (MSAD)", price_growth: 1, rent: null, rent_margin: null });
  assert.deepEqual([metro.title, metro.href, metro.margin], ["Boston, MA", "#/m/14454", undefined]);
  const district = districtPlace({ ...NUMBERS, code: "2500100", metro: "14454", name: "Boston City--Fenway" });
  assert.deepEqual([district.title, district.within, district.href, district.margin?.toFixed(1)], ["Fenway", "Boston City", undefined, "3.9"]);
  assert.equal(districtPlace({ ...NUMBERS, home_value_margin: null, code: "2500100", metro: "14454", name: "Fenway" }).margin, undefined);
});
