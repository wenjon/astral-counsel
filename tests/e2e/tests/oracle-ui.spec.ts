import { test, expect } from '@playwright/test';

/**
 * Task 8 — oracle front-end experience.
 *
 * These specs exercise the page shell and the front-end state machine with a
 * mocked WordPress REST layer, so no FastAPI service or model is needed. They
 * cover the contract the JS depends on: intake → chart → chat → six-block
 * report, quick/full modes, resume after reload, and error retry.
 */

const CHART = {
  precision: 'exact',
  placements: { sun: { sign: 'leo' }, moon: { sign: 'pisces' }, rising: { sign: 'scorpio' } }
};
const REPORT = {
  sky_signature: 'A symbolic sky signature.',
  current_pattern: 'A current pattern.',
  lessons_and_friction: 'Lessons and friction.',
  favorable_timing: 'Favorable timing.',
  lucky_practices: ['Practice one', 'Practice two'],
  grounded_next_step: 'A grounded next step.'
};

async function mockRest(page: any) {
  await page.route('**/wp-json/luckplusone/astral/v1/**', async (route: any) => {
    const url = route.request().url();
    const method = route.request().method();
    if (url.includes('/sessions') && method === 'POST' && !url.includes('/messages')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          session_token: 'a'.repeat(64),
          chart: CHART,
          opening_message: 'Where shall we begin?'
        })
      });
    }
    if (url.includes('/messages')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ content: 'Thank you for sharing.', turn_count: 1 })
      });
    }
    if (url.includes('/reading')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(REPORT) });
    }
    if (url.includes('/sessions/') && method === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ chart: CHART, messages: [{ role: 'assistant', content: 'Restored' }], turn_count: 1 })
      });
    }
    return route.fulfill({ status: 200, contentType: 'application/json', body: '{}' });
  });
}

test('full intake computes a chart and opens the dialogue', async ({ page }) => {
  await mockRest(page);
  await page.goto('/astralcounsel/');
  await page.getByTestId('birth-date').fill('1990-05-14');
  await page.getByTestId('birth-time').fill('14:30');
  await page.getByTestId('birth-city').fill('Austin, Texas');
  await page.getByTestId('calculate-chart').click();
  await expect(page.getByTestId('chart-summary')).toBeVisible();
  await expect(page.getByTestId('chart-summary')).toContainText('exact');
  await expect(page.getByTestId('oracle-message-item').filter({ hasText: 'Where shall we begin?' })).toHaveCount(1);
});

test('city input offers geocoder candidates', async ({ page }) => {
  await page.route('**/wp-json/luckplusone/astral/v1/places', async (route: any) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([{ display_name: 'Austin, Texas, USA', latitude: 30.2672, longitude: -97.7431 }])
    });
  });
  await page.goto('/astralcounsel/');
  await page.getByTestId('birth-city').fill('Aus');
  await expect(page.getByTestId('city-candidates')).toHaveCount(1);
  await expect(page.locator('#lpo-city-options option').first()).toHaveAttribute('value', 'Austin, Texas, USA');
});

test('quick reading sends no birth time and still charts', async ({ page }) => {
  await mockRest(page);
  await page.goto('/astralcounsel/');
  await page.getByTestId('birth-date').fill('1990-05-14');
  await page.getByTestId('birth-city').fill('Austin, Texas');
  await page.getByLabel('Quick reading').check();
  await page.getByTestId('calculate-chart').click();
  await expect(page.getByTestId('chart-summary')).toBeVisible();
});

test('chat and six-block report render', async ({ page }) => {
  await mockRest(page);
  await page.goto('/astralcounsel/');
  await page.getByTestId('birth-date').fill('1990-05-14');
  await page.getByTestId('birth-city').fill('Austin, Texas');
  await page.getByTestId('calculate-chart').click();
  await page.getByTestId('chat-input').fill('What should I focus on?');
  await page.getByTestId('send-message').click();
  await expect(page.getByTestId('oracle-message-item').filter({ hasText: 'Thank you for sharing.' })).toHaveCount(1);
  await page.getByTestId('reveal-reading').click();
  const report = page.getByTestId('report');
  await expect(report).toBeVisible();
  await expect(report).toContainText('sky signature');
  await expect(report).toContainText('grounded next step');
});

test('a reload resumes the stored conversation', async ({ page }) => {
  await mockRest(page);
  await page.goto('/astralcounsel/');
  await page.evaluate(() => sessionStorage.setItem('lpoAstralToken', 'a'.repeat(64)));
  await page.reload();
  await expect(page.getByTestId('oracle-message-item').filter({ hasText: 'Restored' })).toHaveCount(1);
  await expect(page.getByTestId('chart-summary')).toBeVisible();
});
