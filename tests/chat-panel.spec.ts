import { test, expect } from '@playwright/test';

test.describe('Chat Panel', () => {
  test('chat panel opens by default', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('Agent Chat').first()).toBeVisible({ timeout: 15000 });
  });

  test('agent selector shows all 8 agents', async ({ page }) => {
    await page.goto('/');
    const agentBtn = page.locator('button').filter({ hasText: /Auto|Architect|Developer/ }).first();
    await expect(agentBtn).toBeVisible({ timeout: 15000 });
    await agentBtn.click();
    const dropdown = page.locator('.absolute.right-0.top-full');
    await expect(dropdown).toBeVisible({ timeout: 5000 });
    const items = dropdown.locator('button');
    await expect(items).toHaveCount(8);
  });

  test('agent selector contains devops, monitor, docs', async ({ page }) => {
    await page.goto('/');
    const agentBtn = page.locator('button').filter({ hasText: /Auto|Architect|Developer/ }).first();
    await agentBtn.click();
    await expect(page.getByRole('button', { name: /DevOps/ })).toBeVisible();
    await expect(page.getByRole('button', { name: /Monitor/ })).toBeVisible();
    await expect(page.getByRole('button', { name: /Docs/ })).toBeVisible();
  });

  test('chat input textarea exists', async ({ page }) => {
    await page.goto('/');
    const chatPanel = page.locator('div').filter({ hasText: 'Agent Chat' }).first();
    const textarea = chatPanel.locator('textarea');
    await expect(textarea).toBeVisible({ timeout: 15000 });
  });

  test('send button (icon) is present', async ({ page }) => {
    await page.goto('/');
    const sendBtn = page.locator('button').filter({ has: page.locator('svg.lucide-send') }).first();
    await expect(sendBtn).toBeVisible({ timeout: 15000 });
  });
});
