import { expect } from '@playwright/test';
import type { Page } from '@playwright/test';
import { fileURLToPath } from 'node:url';

export const documentPath = fileURLToPath(
  new URL('../../experiments/datasets/synthetic-resumes-v1/dev-data-science.docx', import.meta.url),
);

export async function analyzeFixture(page: Page) {
  await page.getByLabel('Choose resume file').setInputFiles(documentPath);
  const extraction = page.waitForResponse(
    (response) => response.url().includes('/resumes/') && response.url().endsWith('/extract/'),
    { timeout: 30000 },
  );
  await page.getByRole('button', { name: 'Upload and analyze' }).click();
  const response = await extraction;
  expect(response.ok(), `Resume extraction returned HTTP ${response.status()}`).toBe(true);
  await expect(page.getByRole('heading', { name: 'Analysis overview' })).toBeVisible({
    timeout: 30000,
  });
}

export const password = 'Synthetic-browser!2026';

export async function registerCandidate(page: Page, label: string) {
  const email = `${label}-${Date.now()}@example.invalid`;
  await page.goto('/register');
  await page.getByLabel('Full name').fill('Synthetic Candidate');
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByLabel('Confirm password', { exact: true }).fill(password);
  const registration = page.waitForResponse(
    (response) =>
      response.url().endsWith('/auth/register/') && response.request().method() === 'POST',
  );
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  const response = await registration;
  expect(response.status(), 'Registration response').toBe(201);
  await expect(page.getByRole('heading', { name: 'Build your candidate profile' })).toBeVisible();
  return email;
}
