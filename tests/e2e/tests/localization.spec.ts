import { test, expect } from '@playwright/test';

/**
 * Task 7 — interface language follows the page locale.
 * The model's reply language is independent and covered by the Python service
 * tests; these specs only assert the static interface.
 */

test('English and Chinese oracle pages render their own locale and title', async ({ page }) => {
  await page.goto('/astralcounsel/');
  const enShell = page.locator('.lpo-oracle');
  await expect(enShell).toHaveAttribute('data-locale', 'en');
  await expect(enShell.getByRole('heading', { name: 'Astral Counsel' })).toBeVisible();

  await page.goto('/zh/astralcounsel/');
  const zhShell = page.locator('.lpo-oracle');
  await expect(zhShell).toHaveAttribute('data-locale', 'zh');
  await expect(zhShell.getByRole('heading', { name: '星象顾问' })).toBeVisible();
});

test('language switch links to the other locale', async ({ page }) => {
  await page.goto('/astralcounsel/');
  await expect(page.locator('.lpo-oracle .lpo-lang-switch')).toHaveAttribute('href', '/zh/astralcounsel/');
  await page.goto('/zh/astralcounsel/');
  await expect(page.locator('.lpo-oracle .lpo-lang-switch')).toHaveAttribute('href', '/astralcounsel/');
});

test('no local password form is shown to anonymous visitors', async ({ page }) => {
  await page.goto('/astralcounsel/');
  await expect(page.getByText('Continue with Google')).toHaveCount(0);
  await expect(page.locator('input[type="password"]')).toHaveCount(0);
});
