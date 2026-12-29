import assert from "node:assert/strict";
import { test } from "node:test";

import { telemetrySource, telemetrySourceLabel } from "../src/lib/telemetry.ts";

test("telemetrySource marks live rows from row_source or extra.source_kind", () => {
  assert.equal(telemetrySource({ row_source: "live" }), "live");
  assert.equal(telemetrySource({ extra: { source_kind: "live" } }), "live");
  assert.equal(telemetrySource({ extra: { source_kind: "seeded_fixture" } }), "seeded_fixture");
  assert.equal(telemetrySource({}), "seeded_fixture");
});

test("telemetrySourceLabel distinguishes live rows from seeded spike fixtures", () => {
  assert.equal(telemetrySourceLabel("live"), "Live this instance");
  assert.equal(telemetrySourceLabel("seeded_fixture"), "Seeded spike fixtures");
});
