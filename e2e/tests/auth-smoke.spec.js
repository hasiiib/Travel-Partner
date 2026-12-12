const { test, expect } = require("@playwright/test");
const { randomUUID } = require("node:crypto");

test("visitor can register, sign out and sign back in", async ({ page }) => {
  const email = `browser-smoke-${randomUUID()}@example.test`;
  const password = "TravelPartner!2026-Strong";

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/auth/register");
  await expect(page.getByRole("heading", { name: "Create your account" })).toBeVisible();

  await page.getByLabel("Full name").fill("Browser Smoke User");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByLabel("Confirm password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();

  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.getByRole("link", { name: "My trips" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login$/);

  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
});

test("Create account navigation remains readable on desktop and mobile", async ({ page }) => {
  for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
    await page.setViewportSize(viewport);
    await page.goto("/auth/register");

    const createAccount = page.locator(".nav-links .nav-cta");
    await expect(createAccount).toBeVisible();
    const color = await createAccount.evaluate((element) => getComputedStyle(element).color);
    expect(color).toBe("rgb(9, 32, 25)");
  }
});
