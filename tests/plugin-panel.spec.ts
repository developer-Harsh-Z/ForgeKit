import { test, expect } from '@playwright/test';

test.describe('Plugin Panel', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const pluginsBtn = page.locator('button[title="Plugins"]');
    await pluginsBtn.click();
    await page.waitForTimeout(1000);
  });

  test('plugin panel opens', async ({ page }) => {
    await expect(page.getByText('Plugins', { exact: true }).first()).toBeVisible({ timeout: 10000 });
  });

  test('shows installed section', async ({ page }) => {
    await expect(page.getByText('Installed')).toBeVisible({ timeout: 10000 });
  });

  test('shows reload button', async ({ page }) => {
    await expect(page.locator('button[title="Reload plugins"]')).toBeVisible({ timeout: 10000 });
  });

  test('shows MCP tools toggle', async ({ page }) => {
    await expect(page.locator('button[title="MCP tools view"]')).toBeVisible({ timeout: 10000 });
  });
});
