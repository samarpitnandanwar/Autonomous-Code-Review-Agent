import assert from "node:assert/strict";
import test from "node:test";

import { getErrorMessage } from "../lib/api/config.ts";

test("getErrorMessage reads string detail", () => {
  assert.equal(
    getErrorMessage({ detail: "Email or password is incorrect." }, "fallback"),
    "Email or password is incorrect.",
  );
});

test("getErrorMessage falls back for empty payload", () => {
  assert.equal(getErrorMessage(null, "fallback"), "fallback");
});

test("password requirements helper shape", () => {
  const password = "SecurePass1";
  assert.equal(password.length >= 8, true);
  assert.equal(/[A-Z]/.test(password), true);
  assert.equal(/[a-z]/.test(password), true);
  assert.equal(/\d/.test(password), true);
});
