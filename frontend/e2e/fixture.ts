import { expect } from '@playwright/test';
import type { Page } from '@playwright/test';

export const password = 'Synthetic-browser!2026';

export async function registerCandidate(page: Page, label: string) {
  const email = `${label}-${Date.now()}@example.invalid`;
  await page.goto('/register');
  await page.getByLabel('Full name').fill('Synthetic Candidate');
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByLabel('Confirm password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Build your candidate profile' })).toBeVisible();
  return email;
}
