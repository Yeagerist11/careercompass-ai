import { expect, test } from '@playwright/test';
import { password, registerCandidate } from './fixture';

test('registration, login, onboarding, profile update, logout and protected route', async ({
  page,
  context,
}, testInfo) => {
  test.setTimeout(180000);
  const email = await registerCandidate(page, 'onboarding');
  await expect(
    page.getByText('Account created successfully. Welcome to CareerCompass!'),
  ).toBeVisible();
  const refresh = (await context.cookies()).find(
    (cookie) => cookie.name === 'careercompass_refresh',
  );
  expect(refresh?.httpOnly).toBe(true);
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible();
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  // The protected route restores the previous onboarding location after login.
  await expect(page.getByRole('heading', { name: 'Build your candidate profile' })).toBeVisible();
  await page.getByLabel('Professional headline').fill('Aspiring data scientist');
  await page
    .getByLabel('Professional summary')
    .fill('Learning statistical analysis and working on synthetic datasets.');
  await page.getByLabel('Location preference').fill('Remote');
  await page.getByRole('button', { name: 'Save and continue' }).click();
  await page.getByRole('button', { name: 'Add education' }).click();
  await page.getByLabel('Institution').fill('Synthetic Institute');
  await page.getByLabel('Qualification').fill('Computer Science');
  await page.getByLabel('Field of study').fill('Data Science');
  await page.getByRole('button', { name: 'Save education' }).click();
  await expect(page.getByRole('heading', { name: 'Computer Science' })).toBeVisible();
  await page.getByRole('button', { name: 'Continue', exact: true }).click();
  await page
    .getByRole('combobox', { name: 'Skill', exact: true })
    .selectOption({ label: 'Python' });
  await page
    .getByRole('combobox', { name: 'Self-reported proficiency' })
    .selectOption('intermediate');
  await page.getByRole('button', { name: 'Add skill' }).click();
  await expect(page.getByRole('heading', { name: 'Python', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Continue', exact: true }).click();
  await page.getByRole('button', { name: 'Add project' }).click();
  await page.getByLabel('Project title').fill('Synthetic dataset analysis');
  await page
    .getByLabel('Description', { exact: true })
    .fill('Exploratory analysis of synthetic data.');
  await page.getByRole('button', { name: 'Save project' }).click();
  await expect(page.getByRole('heading', { name: 'Synthetic dataset analysis' })).toBeVisible();
  await page.getByRole('button', { name: 'Continue', exact: true }).click();
  await page
    .getByRole('combobox', { name: 'Primary target role' })
    .selectOption({ label: 'Data Scientist' });
  await page.getByRole('combobox', { name: 'Work preference' }).selectOption('remote');
  await page.getByRole('button', { name: 'Save career preferences' }).click();
  await page.getByRole('button', { name: 'Confirm reviewed profile' }).click();
  await expect(page.getByRole('button', { name: 'Profile reviewed' })).toBeDisabled();
  await page.getByRole('button', { name: 'Finish onboarding' }).click();
  await expect(page.getByText('Data Scientist', { exact: true })).toBeVisible();
  await expect(page.getByText('100%', { exact: true })).toBeVisible();
  await page.screenshot({
    path: testInfo.outputPath('authenticated-dashboard.png'),
    fullPage: true,
  });
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'My Profile' })
    .click();
  await page.getByLabel('Professional headline').fill('Junior data scientist');
  await page.getByRole('button', { name: 'Save personal information' }).click();
  await expect(page.getByRole('button', { name: 'Save personal information' })).toBeEnabled();
  await page.reload();
  await expect(page.getByLabel('Professional headline')).toHaveValue('Junior data scientist');
  await expect(page.getByRole('heading', { name: 'Demonstrated skills (0)' })).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath('profile-desktop.png'), fullPage: true });
  await page.setViewportSize({ width: 375, height: 812 });
  await page.screenshot({ path: testInfo.outputPath('profile-mobile.png'), fullPage: false });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  );
  expect(
    await page.evaluate(() =>
      Object.keys(localStorage).some((key) => /token|jwt|refresh|access/i.test(key)),
    ),
  ).toBe(false);
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible();
  await page.goto('/app/profile');
  await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible();
  await expect(page).toHaveURL(/\/login$/);
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'My Profile', exact: true })).toBeVisible();
  await page.setViewportSize({ width: 1440, height: 900 });
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'Settings' })
    .click();
  const newPassword = 'Updated-synthetic-browser!2026';
  await page.getByLabel('Current password', { exact: true }).fill(password);
  await page.getByLabel('New password', { exact: true }).fill(newPassword);
  await page.getByLabel('Confirm new password', { exact: true }).fill(newPassword);
  await page.getByRole('button', { name: 'Change password', exact: true }).click();
  await expect(
    page.getByText('Password changed. Please sign in with your new password.'),
  ).toBeVisible();
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(newPassword);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Settings', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Delete my account' }).click();
  await page.getByLabel('Confirm account password', { exact: true }).fill(newPassword);
  await page.getByRole('button', { name: 'Confirm account deletion' }).click();
  await expect(page.getByText('Your account and profile have been deleted.')).toBeVisible();
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(newPassword);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('alert')).toHaveText('Invalid email or password.');
});
