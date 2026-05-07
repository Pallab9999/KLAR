import { test, expect } from "@playwright/test";

test.describe("Onboarding Flow", () => {
  test("User can log in and view dashboard", async ({ page }) => {
    // Go to login page
    await page.goto("/login");
    
    // Expect the login form
    await expect(page.locator("text=Sign in to KLAR")).toBeVisible();
    
    // We are running against local dev/prod with bypass token
    await page.goto("/authenticate?token=dev-bypass-token");
    
    // Should be redirected to dashboard
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Dashboard should have KPI cards
    await expect(page.locator("text=Active Bottlenecks")).toBeVisible();
    await expect(page.locator("text=Total Friction Cost")).toBeVisible();
  });
});
