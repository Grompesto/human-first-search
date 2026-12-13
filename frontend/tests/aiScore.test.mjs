import assert from "node:assert/strict";
import test from "node:test";
import { compareAIScores, getSignalLevel } from "../src/features/search/utils/aiScore.ts";

test("unknown authorship is distinct from a measured zero", () => {
  assert.equal(getSignalLevel(null), "unknown");
  assert.equal(getSignalLevel(0), "low");
  assert.equal(compareAIScores(null, 0), 1);
  assert.equal(compareAIScores(0, null), -1);
  assert.equal(compareAIScores(null, null), 0);
  assert.deepEqual([null, 90, 0, null, 20].sort(compareAIScores), [0, 20, 90, null, null]);
});
