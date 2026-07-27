import { test, expect } from '@playwright/test';

test.describe('Users Panel', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const usersBtn = page.locator('button[title="Users"]');
    await usersBtn.click();
    await page.waitForTimeout(1000);
  });

  test('users panel opens', async ({ page }) => {
    await expect(page.getByText('Users', { exact: true }).first()).toBeVisible({ timeout: 10000 });
  });

  test('shows create user form', async ({ page }) => {
    await expect(page.locator('input[placeholder*="Username"]').first()).toBeVisible({ timeout: 10000 });
    await expect(page.locator('input[placeholder*="Email"]').first()).toBeVisible();
  });

  test('has role selector', async ({ page }) => {
    const select = page.locator('select').first();
    await expect(select).toBeVisible({ timeout: 10000 });
    await expect(select.locator('option').filter({ hasText: 'admin' })).toBeAttached();
    await expect(select.locator('option').filter({ hasText: 'developer' })).toBeAttached();
    await expect(select.locator('option').filter({ hasText: 'viewer' })).toBeAttached();
  });
});
