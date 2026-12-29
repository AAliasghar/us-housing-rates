import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import type { Metro } from "../src/data.ts";
import { calculate, isAbove, median, monthlyPayment, nearbyRates, shareMargin } from "../src/lib/affordability.ts";

// The Python calculation is tested with the same file, so both must agree.
type Case = { loan: number; rate: number; years: number; payment: number };
const CASES: Case[] = JSON.parse(readFileSync(new URL("../../tests/payment_cases.json", import.meta.url), "utf-8"));

const METRO = { code: "1", name: "Test, TX", home_price: 250_000, household_income: 80_000 } as Metro;

test("the payment is the same as in Python", () => {
  assert.ok(CASES.length > 0);
  for (const { loan, rate, years, payment } of CASES) assert.equal(monthlyPayment(loan, rate, years).toFixed(2), payment.toFixed(2));
});

test("the loan is the price without the down payment, and the share compares a month with a month", () => {
  const { payment, share } = calculate(METRO, { rate: 7, downPayment: 20, years: 30 });
  assert.equal(payment.toFixed(2), "1330.60"); // a loan of 200,000
  assert.equal(share.toFixed(1), "20.0");
});

test("exactly 30% is not above the limit", () => {
  assert.equal(isAbove({ share: 30 }), false);
  assert.equal(isAbove({ share: 30.01 }), true);
});

test("the median is the middle value, or the average of the two in the middle", () => {
  assert.equal(median([9, 1, 5]), 5);
  assert.equal(median([9, 1, 5, 6]), 5.5);
});

test("nearby rates are round, also for quarter points", () => {
  assert.deepEqual(nearbyRates(6.75), [4.75, 5.75, 6.75, 7.75, 8.75]);
  assert.deepEqual(nearbyRates(2), [0, 1, 2, 3, 4]);
});

test("the margin of a share grows with both margins of error", () => {
  // 5% and 12% of error together: the square root of 25 + 144 is 13.
  assert.equal(shareMargin(30, 100_000, 5_000, 50_000, 6_000).toFixed(2), "3.90");
  assert.equal(shareMargin(30, 100_000, 0, 50_000, 0), 0);
});
