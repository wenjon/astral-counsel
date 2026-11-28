import { test, expect } from '@playwright/test';

/**
 * Task 6.4/6.5 — knowledge mode browser contract.
 *
 * These specs target /astralcounsel/ and /zh/astralcounsel/, which are created in Task 7.
 * They are committed now as the contract; run them once the pages exist:
 *   npx playwright test tests/e2e/tests/knowledge-mode.spec.ts
 */

test('knowledge mode is off by default and leaks no sources', async ({ page }) => {
  await page.goto('/astralcounsel/');
  await expect(page.getByTestId('knowledge-notes')).toHaveCount(0);
  const body = await page.content();
  expect(body).not.toContain('lpoAstralSources');
  expect(body).not.toContain('https://www.vogue.com');
});

test('knowledge mode is session scoped', async ({ page }) => {
  await page.goto('/astralcounsel/?astral_sources=1');
  await expect(page.getByTestId('knowledge-notes')).toBeVisible();
  await page.reload();
  await expect(page.getByTestId('knowledge-notes')).toBeVisible();
  await page.goto('/astralcounsel/?astral_sources=0');
  await expect(page.getByTestId('knowledge-notes')).toHaveCount(0);
});

test('knowledge mode survives a language switch and keeps English articles', async ({ page }) => {
  await page.goto('/astralcounsel/?astral_sources=1');
  await expect(page.getByTestId('knowledge-notes')).toBeVisible();
  await page.goto('/zh/astralcounsel/');
  await expect(page.getByTestId('knowledge-notes')).toBeVisible();
  const panel = await page.getByTestId('knowledge-notes').innerText();
  expect(panel).toContain('Birth Chart');
});

test('a fresh browser context starts with knowledge mode off', async ({ browser }) => {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto('/astralcounsel/');
  await expect(page.getByTestId('knowledge-notes')).toHaveCount(0);
  await context.close();
});
