import { test, expect } from '@playwright/test';

/**
 * Task 7 — anonymous consultation page shell.
 *
 * The full multi-turn reading (chart calculation, chat, six-block report)
 * requires the FastAPI service to be deployed on the Oracle host and is part
 * of Task 9 deployment acceptance. These specs assert the anonymous-first
 * page contract that is available now: intake controls, no registration wall,
 * and no knowledge-source leakage by default.
 */

test('anonymous visitor gets the intake form without a registration wall', async ({ page }) => {
  await page.goto('/astralcounsel/');
  await expect(page.getByTestId('birth-date')).toBeVisible();
  await expect(page.getByTestId('birth-time')).toBeVisible();
  await expect(page.getByTestId('birth-city')).toBeVisible();
  await expect(page.getByTestId('calculate-chart')).toBeVisible();
  await expect(page.getByTestId('chat-input')).toBeVisible();
  await expect(page.getByText('Continue with Google')).toHaveCount(0);
});

test('default page leaks no knowledge sources', async ({ page }) => {
  await page.goto('/astralcounsel/');
  await expect(page.getByTestId('knowledge-notes')).toHaveCount(0);
  const html = await page.content();
  expect(html).not.toContain('https://www.vogue.com');
  expect(html).not.toContain('lpoAstralSources=1');
});
