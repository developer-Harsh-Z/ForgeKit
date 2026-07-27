import { test, expect } from '@playwright/test';

test.describe('Projects Panel', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const projectsBtn = page.locator('button[title="Projects"]');
    await projectsBtn.click();
    await page.waitForTimeout(1000);
  });

  test('projects panel opens', async ({ page }) => {
    await expect(page.getByText('Projects', { exact: true }).first()).toBeVisible({ timeout: 10000 });
  });

  test('shows create project form', async ({ page }) => {
    await expect(page.locator('input[placeholder*="name"]').first()).toBeVisible({ timeout: 10000 });
  });
});
