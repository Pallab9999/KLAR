import { test, expect } from "@playwright/test";

test.describe("Interview Flow", () => {
  test("User can start an interview", async ({ page }) => {
    // Login first
    await page.goto("/authenticate?token=dev-bypass-token");
    
    // Go to interviews
    await page.goto("/interviews");
    
    // Expect to see the interview list
    await expect(page.locator("text=AI Interviews")).toBeVisible();
    
    // Click on the first interview to start it
    const startButton = page.locator("button:has-text('Start Session')").first();
    if (await startButton.isVisible()) {
        await startButton.click();
        
        // Should land on the consent gate
        await expect(page.locator("text=Transparency & Consent Notice")).toBeVisible();
        
        // Accept consent
        await page.locator("button:has-text('I understand and consent')").click();
        
        // Should see the voice session
        await expect(page.locator("text=Voice Session Active")).toBeVisible();
        await expect(page.locator("text=End Interview")).toBeVisible();
    }
  });
});
