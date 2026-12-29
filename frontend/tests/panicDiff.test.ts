import assert from "node:assert/strict";
import { test } from "node:test";

import { buildDiffTokens, splitCustomActions, stripNegation } from "../src/lib/panicDiff.ts";

test("buildDiffTokens marks removed and added words from backtrack ops", () => {
  const tokens = buildDiffTokens({
    raw_transcript: "paani daalo nahi wait metal lid se dhak do",
    cleaned_text: "metal lid se dhak do",
    ops: [
      { type: "delete", raw: ["paani", "daalo", "nahi", "wait"], cleaned: [] },
      { type: "equal", raw: ["metal", "lid", "se", "dhak", "do"], cleaned: ["metal", "lid", "se", "dhak", "do"] },
    ],
    removed_words: ["paani", "daalo", "nahi", "wait"],
    added_words: [],
    removed_count: 4,
    added_count: 0,
    changed: true,
    summary: "Removed: paani daalo nahi wait",
  });
  assert.deepEqual(tokens, [
    { kind: "removed", text: "paani daalo nahi wait" },
    { kind: "equal", text: "metal lid se dhak do" },
  ]);
});

test("buildDiffTokens renders replace ops as removed then added", () => {
  const tokens = buildDiffTokens({
    raw_transcript: "paani daalo metal lead",
    cleaned_text: "metal lid",
    ops: [
      { type: "delete", raw: ["paani", "daalo"], cleaned: [] },
      { type: "replace", raw: ["metal", "lead"], cleaned: ["metal", "lid"] },
    ],
    removed_words: ["paani", "daalo", "metal", "lead"],
    added_words: ["metal", "lid"],
    removed_count: 4,
    added_count: 2,
    changed: true,
    summary: "Removed: paani daalo metal lead -> Added: metal lid",
  });
  assert.deepEqual(tokens, [
    { kind: "removed", text: "paani daalo" },
    { kind: "removed", text: "metal lead" },
    { kind: "added", text: "metal lid" },
  ]);
});

test("buildDiffTokens falls back to cleaned text when no ops exist", () => {
  const tokens = buildDiffTokens(null, "raw call", "cleaned call");
  assert.deepEqual(tokens, [{ kind: "equal", text: "cleaned call" }]);
  assert.deepEqual(buildDiffTokens(undefined, "raw only", ""), [{ kind: "equal", text: "raw only" }]);
});

test("splitCustomActions keeps Do's safe and labels stripped Don'ts unsafe", () => {
  const groups = splitCustomActions(
    ["Turn off the stove", "Cover the pan with a metal lid"],
    ["Do NOT pour water on the pan", "Never carry the burning pan outside", "Do NOT use glass"],
  );
  assert.deepEqual(groups.safe, [
    "Turn off the stove and Cover the pan with a metal lid",
    "Turn off the stove",
  ]);
  assert.deepEqual(groups.unsafe, ["pour water on the pan", "carry the burning pan outside"]);
});

test("stripNegation removes leading prohibition words", () => {
  assert.equal(stripNegation("Do NOT pour water on the pan"), "pour water on the pan");
  assert.equal(stripNegation("Never touch the panel"), "touch the panel");
  assert.equal(stripNegation("Don't give water"), "give water");
  assert.equal(stripNegation("Pour water"), "Pour water");
});
