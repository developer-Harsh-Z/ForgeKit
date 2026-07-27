import { test, expect } from '@playwright/test';

test.describe('Sandbox Panel', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const sandboxBtn = page.locator('button[title="Sandbox"]');
    await sandboxBtn.click();
    await page.waitForTimeout(1000);
  });

  test('sandbox panel opens', async ({ page }) => {
    await expect(page.getByText('Code Sandbox').first()).toBeVisible({ timeout: 10000 });
  });

  test('language selector exists with Python and JavaScript', async ({ page }) => {
    const select = page.locator('select').first();
    await expect(select).toBeVisible({ timeout: 10000 });
    await expect(select.locator('option').filter({ hasText: 'Python' })).toBeAttached();
    await expect(select.locator('option').filter({ hasText: 'JavaScript' })).toBeAttached();
  });

  test('code textarea exists', async ({ page }) => {
    await expect(page.locator('textarea').first()).toBeVisible({ timeout: 10000 });
  });

  test('run button exists', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Run' }).first()).toBeVisible({ timeout: 10000 });
  });

  test('can type code in the textarea', async ({ page }) => {
    const textarea = page.locator('textarea').first();
    await textarea.fill('print("Hello, World!")');
    await expect(textarea).toHaveValue('print("Hello, World!")');
  });
});
