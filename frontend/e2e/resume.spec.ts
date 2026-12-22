import { expect, test } from '@playwright/test';
import { fileURLToPath } from 'node:url';
import { password, registerCandidate } from './fixture';

const documentPath = fileURLToPath(
  new URL('../../experiments/datasets/synthetic-resumes-v1/dev-data-science.docx', import.meta.url),
);

test('login, upload, extract, correct, import profile and delete resume', async ({
  page,
}, testInfo) => {
  test.setTimeout(180000);
  const email = await registerCandidate(page, 'resume');
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'Resume Analyzer' })
    .click();
  await expect(page.getByRole('heading', { name: 'Upload your resume' })).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath('resume-upload.png'), fullPage: true });
  await page.getByLabel('Choose resume file').setInputFiles(documentPath);
  await page.getByRole('button', { name: 'Upload and analyze' }).click();
  await expect(page.getByRole('heading', { name: 'Analysis overview' })).toBeVisible({
    timeout: 30000,
  });
  await expect(page.getByText('Resume-reported claims.', { exact: false })).toBeVisible();
  await page.getByRole('heading', { name: 'Analysis overview' }).scrollIntoViewIfNeeded();
  await page.screenshot({ path: testInfo.outputPath('resume-analysis.png') });
  const skills = page.getByRole('heading', { name: 'Extracted skills & evidence' }).locator('..');
  await expect(skills.getByText('Python', { exact: true })).toBeVisible();
  await skills.screenshot({ path: testInfo.outputPath('extracted-skills.png') });
  const recommendations = page
    .getByRole('heading', { name: 'Improvement recommendations' })
    .locator('..');
  await recommendations.screenshot({
    path: testInfo.outputPath('improvement-recommendations.png'),
  });
  await page.getByLabel('Institution', { exact: true }).fill('Corrected Synthetic Institute');
  await page.getByRole('button', { name: 'Review selected import' }).click();
  await page.getByRole('button', { name: 'Confirm profile import' }).click();
  await expect(page.getByText('Profile import confirmed.', { exact: false })).toBeVisible();
  await page.getByText('Profile import confirmed.', { exact: false }).scrollIntoViewIfNeeded();
  await page.screenshot({ path: testInfo.outputPath('profile-import-confirmation.png') });
  await page.getByRole('link', { name: 'View saved profile' }).click();
  await expect(page.getByText('Corrected Synthetic Institute', { exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Resume-reported skills (5)' })).toBeVisible();
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'Resume Analyzer' })
    .click();
  await page.getByRole('button', { name: 'View', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Analysis overview' })).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: testInfo.outputPath('resume-mobile.png') });
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.getByRole('button', { name: 'Delete dev-data-science.docx' }).click();
  await page.getByRole('button', { name: 'Confirm delete' }).click();
  await expect(page.getByRole('heading', { name: 'No resumes yet' })).toBeVisible();
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'My Profile' })
    .click();
  await expect(page.getByRole('heading', { name: 'Resume-reported skills (0)' })).toBeVisible();
  await expect(page.getByText('Corrected Synthetic Institute', { exact: true })).toHaveCount(0);
});
