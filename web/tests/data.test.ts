import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import type { MetroFile } from "../src/data.ts";

const file: MetroFile = JSON.parse(readFileSync(new URL("../public/data/metros.json", import.meta.url), "utf-8"));

test("the data file of the repo has what the pages need", () => {
  assert.ok(file.metros.length > 400);
  assert.equal(new Set(file.metros.map(({ code }) => code)).size, file.metros.length);
  for (const metro of file.metros) {
    assert.match(metro.code, /^\d{5}$/);
    assert.ok(metro.home_price > 0 && metro.household_income > 0, metro.name);
    // The price is rounded to a dollar, and the growth to four digits.
    assert.ok(Math.abs(metro.home_price - metro.home_value * metro.price_growth) < metro.home_value * 0.0001 + 1, metro.name);
  }
});
