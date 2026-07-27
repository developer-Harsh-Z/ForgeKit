import { test, expect } from '@playwright/test';

test.describe('Browser Panel', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const browserBtn = page.locator('button[title="Browser"]');
    await browserBtn.click();
    await page.waitForTimeout(1000);
  });

  test('browser panel opens', async ({ page }) => {
    await expect(page.getByText('Browser Testing').first()).toBeVisible({ timeout: 10000 });
  });

  test('URL input field exists', async ({ page }) => {
    await expect(page.locator('input[placeholder*="localhost"]').first()).toBeVisible({ timeout: 10000 });
  });

  test('screenshot button exists', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Screenshot' }).first()).toBeVisible({ timeout: 10000 });
  });

  test('test button exists', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Test' }).first()).toBeVisible({ timeout: 10000 });
  });

  test('console logs button exists', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Console Logs' }).first()).toBeVisible({ timeout: 10000 });
  });
});
