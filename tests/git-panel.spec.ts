import { test, expect } from '@playwright/test';

test.describe('Git Panel', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const gitBtn = page.locator('button[title="Git"]');
    await gitBtn.click();
    await page.waitForTimeout(1500);
  });

  test('git panel opens when clicking Git icon', async ({ page }) => {
    await expect(page.getByText('Git', { exact: true }).first()).toBeVisible({ timeout: 10000 });
  });

  test('shows refresh button', async ({ page }) => {
    await expect(page.locator('button[title="Refresh status"]')).toBeVisible({ timeout: 10000 });
  });

  test('git panel shows status or init prompt', async ({ page }) => {
    await page.waitForTimeout(3000);
    const panel = page.locator('.flex-1.overflow-y-auto.p-3.space-y-3');
    await expect(panel).toBeVisible({ timeout: 10000 });
    const content = await panel.textContent();
    expect(content && content.length > 0).toBeTruthy();
  });
});
