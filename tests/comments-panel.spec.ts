import { test, expect } from '@playwright/test';

test.describe('Comments Panel', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const commentsBtn = page.locator('button[title="Comments"]');
    await commentsBtn.click();
    await page.waitForTimeout(1000);
  });

  test('comments panel opens', async ({ page }) => {
    await expect(page.getByText('Comments', { exact: true }).first()).toBeVisible({ timeout: 10000 });
  });

  test('shows create comment form', async ({ page }) => {
    await expect(page.locator('input[placeholder="File path"]').first()).toBeVisible({ timeout: 10000 });
  });

  test('has line number input', async ({ page }) => {
    await expect(page.locator('input[placeholder="Line"]').first()).toBeVisible({ timeout: 10000 });
  });

  test('has comment content input', async ({ page }) => {
    await expect(page.locator('input[placeholder="Comment content"]').first()).toBeVisible({ timeout: 10000 });
  });
});
