import { test, expect } from '@playwright/test';

test.describe('Terminal Panel', () => {
  test('terminal panel is visible', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    await expect(page.getByText('Terminal', { exact: true }).first()).toBeVisible({ timeout: 15000 });
  });

  test('terminal renders xterm canvas', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(3000);
    const xterm = page.locator('.xterm');
    await expect(xterm).toBeVisible({ timeout: 15000 });
  });

  test('terminal has a terminal container div', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const termDiv = page.locator('.xterm-screen');
    await expect(termDiv).toBeVisible({ timeout: 15000 });
  });
});
