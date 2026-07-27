import { test, expect } from '@playwright/test';

test.describe('Preview Panel', () => {
  test('preview panel is visible', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    await expect(page.locator('text=Preview')).toBeVisible({ timeout: 15000 });
  });

  test('preview iframe renders content', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(3000);
    const iframe = page.locator('iframe');
    await expect(iframe).toBeVisible({ timeout: 15000 });
  });

  test('preview shows HTML content from active file', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(3000);
    const iframe = page.locator('iframe');
    await expect(iframe).toBeVisible({ timeout: 15000 });
    const frame = iframe.contentFrame();
    if (frame) {
      await expect(frame.locator('text=Welcome to ForgeKit')).toBeVisible({ timeout: 10000 });
    }
  });
});
