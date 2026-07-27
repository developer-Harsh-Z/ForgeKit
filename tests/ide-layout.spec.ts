import { test, expect } from '@playwright/test';

test.describe('IDE Layout & Core UI', () => {
  test('page loads and shows the IDE', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('ForgeKit', { exact: true }).first()).toBeVisible({ timeout: 15000 });
  });

  test('header shows ForgeKit brand and nav', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('ForgeKit', { exact: true }).first()).toBeVisible({ timeout: 15000 });
    await expect(page.getByText('File', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('Edit', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('View', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('Agents', { exact: true }).first()).toBeVisible();
  });

  test('file tree shows default files', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('index.html', { exact: true }).first()).toBeVisible({ timeout: 15000 });
    await expect(page.getByText('styles.css', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('app.py', { exact: true }).first()).toBeVisible();
  });

  test('sidebar navigation shows all 8 tool icons', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const sidebar = page.locator('div.w-10');
    await expect(sidebar).toBeVisible({ timeout: 15000 });
    const buttons = sidebar.locator('button');
    await expect(buttons).toHaveCount(8);
  });

  test('file tabs are clickable and switch active file', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(2000);
    const tab = page.locator('button').filter({ hasText: 'styles.css' }).nth(1);
    await expect(tab).toBeVisible({ timeout: 15000 });
    await tab.click();
    await expect(tab).toHaveClass(/bg-\[#0a0a0f\]/);
  });

  test('code editor loads with CodeMirror content', async ({ page }) => {
    await page.goto('/');
    await page.waitForTimeout(3000);
    const editor = page.locator('.cm-editor');
    await expect(editor).toBeVisible({ timeout: 15000 });
  });
});
