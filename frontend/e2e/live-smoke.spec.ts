import { expect, test } from '@playwright/test';
import { registerCandidate } from './fixture';
import { scan } from './accessibility';

test('live workspace connects to Django and supports navigation and theme', async ({
  page,
}, testInfo) => {
  const health = page.waitForResponse((response) => response.url().endsWith('/api/v1/health/'));
  const readiness = page.waitForResponse((response) =>
    response.url().endsWith('/api/v1/health/ready/'),
  );
  await registerCandidate(page, 'shell');
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'Dashboard' })
    .click();
  expect((await health).status()).toBe(200);
  expect((await readiness).status()).toBe(200);
  await expect(page.getByText('API connected', { exact: true })).toBeVisible();
  await expect(page.getByText('CareerCompass API is healthy')).toBeVisible();
  await expect(page.getByText('Database ready', { exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  await page.goto('/app');
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  await page.keyboard.press('Tab');
  const skip = page.getByRole('link', { name: 'Skip to main content' });
  await expect(skip).toBeFocused();
  await expect(skip).toHaveCSS('outline-style', 'solid');
  await page.keyboard.press('Enter');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('main').getByRole('link', { name: 'My Profile' })).toBeFocused();
  await page.screenshot({ path: testInfo.outputPath('dashboard.png'), fullPage: true });
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'My Profile' })
    .click();
  await expect(page.getByRole('heading', { name: 'My Profile', exact: true })).toBeVisible();
  await expect(
    page.getByRole('heading', { name: 'Personal and professional information' }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Switch to dark theme' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await scan(page, testInfo, 'profile-dark');
  await page.setViewportSize({ width: 375, height: 812 });
  await page.getByRole('button', { name: 'Open navigation' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog', { name: 'Navigation' })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Open navigation' })).toBeFocused();
  await page.keyboard.press('Enter');
  await page
    .getByRole('dialog', { name: 'Navigation' })
    .getByRole('link', { name: 'Dashboard' })
    .click();
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
});
