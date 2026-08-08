import assert from "node:assert/strict";
import test from "node:test";

import { env } from "../lib/env.ts";

test("env exposes required public service URLs", () => {
  assert.ok(env.apiUrl.length > 0);
  assert.ok(env.aiServiceUrl.length > 0);
  assert.equal(env.appName, "CodeGuardian AI");
});
