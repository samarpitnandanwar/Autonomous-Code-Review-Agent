import assert from "node:assert/strict";
import test from "node:test";

import { cn } from "../lib/utils.ts";
import { mainNavigation, brand } from "../lib/navigation/config.ts";
import { colors, typography } from "../lib/constants/design-tokens.ts";

test("cn merges class names", () => {
  assert.equal(cn("px-2", "px-4"), "px-4");
});

test("navigation config exposes required destinations", () => {
  const hrefs = mainNavigation.flatMap((section) =>
    section.items.map((item) => item.href),
  );
  for (const href of [
    "/dashboard",
    "/projects",
    "/reviews",
    "/reports",
    "/ai-chat",
    "/analytics",
    "/organization",
    "/organization/members",
    "/organization/teams",
    "/organization/activity",
    "/settings",
    "/integrations",
  ]) {
    assert.ok(hrefs.includes(href), `missing ${href}`);
  }
  assert.equal(brand.name, "CodeGuardian AI");
});

test("design tokens include CodeGuardian palette", () => {
  assert.equal(colors.background, "#0B1020");
  assert.equal(colors.primary, "#3B82F6");
  assert.ok(typography.pageTitle.includes("text-"));
});
