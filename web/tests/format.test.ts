import assert from "node:assert/strict";
import { test } from "node:test";

import { formatDollars, formatEstimate, formatGrowth, formatMetro, formatMonth, formatPrice, formatQuarter, formatRate, formatShare, isDivision, splitDistrict } from "../src/lib/format.ts";

test("money", () => {
  assert.equal(formatDollars(1330.6), "$1,331");
  assert.equal(formatPrice(244_724), "$245,000");
  assert.equal(formatEstimate(218_400, 16_177), "$218,400\u00a0± $16,177");
  assert.equal(formatEstimate(218_400, null), "$218,400");
});

test("percent", () => {
  assert.equal(formatShare(27.04), "27.0%");
  assert.equal(formatRate(7), "7%");
  assert.equal(formatRate(6.75), "6.75%");
  assert.equal(formatGrowth(1.1205), "+12.1%");
  assert.equal(formatGrowth(0.974), "\u22122.6%");
  assert.equal(formatGrowth(1.0001), "0.0%");
});

test("names and quarters", () => {
  assert.equal(formatMetro("Boston, MA (MSAD)"), "Boston, MA");
  assert.equal(isDivision("Boston, MA (MSAD)"), true);
  assert.equal(isDivision("Abilene, TX"), false);
  assert.equal(formatQuarter(2026, 3), "third quarter of 2026");
});

test("the name of a district says what it is a part of", () => {
  assert.deepEqual(splitDistrict("Chicago City (North)--Lake View & Lincoln Park"), { title: "Lake View & Lincoln Park", within: "Chicago City (North)" });
  assert.deepEqual(splitDistrict("South Region--Harrison County--Biloxi City"), { title: "Biloxi City", within: "Harrison County, South Region" });
  assert.deepEqual(splitDistrict("Phoenix City (Northeast)"), { title: "Phoenix City (Northeast)" });
});

test("a month", () => {
  assert.equal(formatMonth(2026, 12), "December 2026");
});
