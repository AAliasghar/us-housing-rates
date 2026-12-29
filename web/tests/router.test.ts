import assert from "node:assert/strict";
import { test } from "node:test";

import { parseRoute } from "../src/router.ts";

test("addresses open their page", () => {
  assert.deepEqual(parseRoute(""), { page: "overview" });
  assert.deepEqual(parseRoute("#/"), { page: "overview" });
  assert.deepEqual(parseRoute("#/m/10180"), { page: "metro", code: "10180" });
  assert.deepEqual(parseRoute("#/method"), { page: "method" });
  assert.deepEqual(parseRoute("#limits"), { page: "method", section: "limits" });
});

test("other addresses open no page", () => {
  assert.deepEqual(parseRoute("#/m"), { page: "not-found" });
  assert.deepEqual(parseRoute("#/abc"), { page: "not-found" });
});
