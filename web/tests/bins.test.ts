import assert from "node:assert/strict";
import { test } from "node:test";

import { BURDEN_LIMIT, isAbove } from "../src/lib/affordability.ts";
import { countBins, END } from "../src/lib/bins.ts";

test("every share is counted once, also far above the last bar", () => {
  const bins = countBins([0, 14.3, 29.9, 30, 30.1, 89, 90, 140]);
  assert.equal(bins.reduce((sum, { count }) => sum + count, 0), 8);
  assert.equal(bins.at(-1)!.to, END);
  assert.equal(bins.at(-1)!.count, 3);
});

test("the bars above the limit hold exactly the shares above the limit", () => {
  const shares = [27.4, 29.99, 30, 30.01, 32.5, 32.6, 61];
  const inBars = countBins(shares).filter(({ from }) => from >= BURDEN_LIMIT).reduce((sum, { count }) => sum + count, 0);
  assert.equal(inBars, shares.filter((share) => isAbove({ share })).length);
});
