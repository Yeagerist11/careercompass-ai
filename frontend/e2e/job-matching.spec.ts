import { expect, test } from '@playwright/test';
import { analyzeFixture, password, registerCandidate } from './fixture';
import { scan } from './accessibility';

test('complete career workflow from registration and resume import to dashboard', async ({
  page,
}, testInfo) => {
  test.setTimeout(240000);
  const email = await registerCandidate(page, 'job-matching');
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'My Profile' })
    .click();
  await page.getByLabel('Professional headline').fill('Synthetic backend candidate');
  await page
    .getByLabel('Professional summary')
    .fill('Build backend services and optimize database queries. Write test cases.');
  await page.getByRole('button', { name: 'Save personal information' }).click();
  await page
    .getByRole('combobox', { name: 'Skill', exact: true })
    .selectOption({ label: 'Python' });
  await page.getByRole('button', { name: 'Add skill', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Python', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Add experience', exact: true }).click();
  await page.getByLabel('Organization', { exact: true }).fill('Synthetic Institute');
  await page.getByLabel('Role or job title').fill('Backend Developer');
  await page
    .getByLabel('Description', { exact: true })
    .fill('Built backend services and optimized database queries.');
  await page.getByLabel('Start date', { exact: true }).fill('2026-01-01');
  await page.getByLabel('End date', { exact: true }).fill('2026-06-30');
  await page.getByRole('button', { name: 'Save experience' }).click();
  await expect(page.getByRole('heading', { name: 'Backend Developer', exact: true })).toBeVisible();
  const known = page.getByLabel(
    'I have reviewed my work experience, including if I have none to record.',
  );
  await known.click();
  await expect(known).toBeChecked();
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'Resume Analyzer' })
    .click();
  await analyzeFixture(page);
  await scan(page, testInfo, 'resume');
  await page.getByRole('button', { name: 'Review selected import' }).click();
  await page.getByRole('button', { name: 'Confirm profile import' }).click();
  await expect(page.getByText('Profile import confirmed.', { exact: false })).toBeVisible();
  await page.getByRole('link', { name: 'View saved profile' }).click();
  await expect(page.getByRole('heading', { name: /Resume-reported skills \([1-9]/ })).toBeVisible();
  await page.getByRole('button', { name: 'Confirm reviewed profile' }).click();
  await expect(page.getByRole('button', { name: 'Profile reviewed' })).toBeVisible();
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'Job Matching' })
    .click();
  await page.getByLabel('Job title', { exact: true }).fill('Synthetic Backend Developer');
  await page.getByLabel('Company', { exact: true }).fill('Synthetic Company');
  await page
    .getByLabel('Job description', { exact: true })
    .fill(
      'Required qualifications: Python, Django, Postgres\nPreferred qualifications: Docker\nExperience: 12 months of backend development experience\nResponsibilities: Build backend services, optimize database queries and write tests.',
    );
  await page
    .getByRole('heading', { name: 'Add a job description' })
    .locator('..')
    .screenshot({ path: testInfo.outputPath('job-submission.png') });
  await page.getByRole('button', { name: 'Save and extract requirements' }).click();
  await expect(page.getByRole('heading', { name: 'Review job requirements' })).toBeVisible();
  await expect(page.getByLabel('Priority for Python')).toHaveValue('required');
  await expect(page.getByLabel('Priority for Docker')).toHaveValue('preferred');
  await page
    .getByRole('heading', { name: 'Review job requirements' })
    .locator('xpath=ancestor::section[1]')
    .screenshot({ path: testInfo.outputPath('extracted-requirements.png') });
  await page.getByRole('button', { name: 'Confirm requirements' }).click();
  await expect(page.getByText('Job requirements confirmed.', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Calculate compatibility' }).click();
  const report = page.getByRole('heading', { name: 'Compatibility report' });
  await expect(report).toBeVisible({ timeout: 90000 });
  await scan(page, testInfo, 'match');
  await expect(page.getByText('6 months', { exact: true })).toBeVisible();
  await report
    .locator('xpath=ancestor::section[1]')
    .screenshot({ path: testInfo.outputPath('compatibility-report.png') });
  const factor = page.getByRole('heading', { name: 'Factor contributions' }).locator('..');
  await expect(factor.locator('svg.recharts-surface')).toBeVisible();
  await expect(factor.locator('svg.recharts-surface')).not.toHaveAttribute('tabindex', '0');
  await factor.screenshot({ path: testInfo.outputPath('factor-contributions.png') });
  await page
    .getByRole('heading', { name: 'Matched and missing skills' })
    .locator('..')
    .screenshot({ path: testInfo.outputPath('matched-missing-skills.png') });
  await page.getByRole('button', { name: 'Add job', exact: true }).click();
  await page.getByLabel('Job title', { exact: true }).fill('Synthetic Interface Developer');
  await page.getByLabel('Company', { exact: true }).fill('Synthetic Studio');
  await page
    .getByLabel('Job description', { exact: true })
    .fill(
      'Required qualifications: ReactJS, TypeScript, CSS\nPreferred qualifications: Git\nResponsibilities: Design web interfaces and test components.',
    );
  await page.getByRole('button', { name: 'Save and extract requirements' }).click();
  await expect(page.getByLabel('Priority for React')).toHaveValue('required');
  await page.getByRole('button', { name: 'Confirm requirements' }).click();
  await expect(page.getByText('Job requirements confirmed.', { exact: true })).toBeVisible();
  const comparison = page.getByRole('group', { name: 'Select jobs to compare' });
  await comparison.getByLabel('Synthetic Backend Developer', { exact: true }).check();
  await comparison.getByLabel('Synthetic Interface Developer', { exact: true }).check();
  await page.getByRole('button', { name: 'Rank selected jobs' }).click();
  await expect(page.getByRole('heading', { name: 'Ranked jobs' })).toBeVisible({ timeout: 90000 });
  await page.getByRole('heading', { name: 'Ranked jobs' }).scrollIntoViewIfNeeded();
  await page.screenshot({ path: testInfo.outputPath('ranked-jobs.png') });
  await page.getByRole('button', { name: 'Open report', exact: true }).first().click();
  await expect(report).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await report.scrollIntoViewIfNeeded();
  await page.screenshot({ path: testInfo.outputPath('job-matching-mobile.png') });
  await page.setViewportSize({ width: 1440, height: 900 });
  await page
    .getByRole('navigation', { name: 'Main navigation' })
    .getByRole('link', { name: 'Dashboard' })
    .click();
  await expect(page.getByRole('heading', { name: 'Saved jobs (2)' })).toBeVisible();
  await expect(page.getByText('dev-data-science.docx', { exact: true })).toBeVisible();
  await expect(page.locator('.dashboard-chart svg.recharts-surface')).toBeVisible();
  await scan(page, testInfo, 'dashboard-desktop');
  const chart = page.locator('.dashboard-chart svg.recharts-surface');
  await expect(chart).not.toHaveAttribute('tabindex', '0');
  await expect(page.locator('.dashboard-chart [tabindex="0"]')).toHaveCount(0);
  await testInfo.attach('chart-focus.json', {
    body: JSON.stringify(
      await chart.evaluate((svg) => ({
        tabIndex: svg.getAttribute('tabindex'),
        role: svg.getAttribute('role'),
        hiddenAncestor: !!svg.closest('[aria-hidden="true"]'),
      })),
    ),
    contentType: 'application/json',
  });
  await expect(page.getByRole('heading', { name: 'Priority skill gaps' })).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath('dashboard-desktop.png'), fullPage: true });
  for (const width of [768, 375]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(chart).toBeVisible();
    // Recharts updates its existing SVG asynchronously after the container resizes.
    await expect
      .poll(() =>
        chart.evaluate((svg) => svg.clientWidth === svg.closest('.dashboard-chart')?.clientWidth),
      )
      .toBe(true);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
      width,
    );
    await page.screenshot({ path: testInfo.outputPath(`dashboard-${width}.png`), fullPage: true });
  }
  await page.getByRole('link', { name: 'View skill gaps' }).click();
  await expect(page.getByRole('heading', { name: 'Skill-Gap Analysis' })).toBeVisible();
  await expect(page.getByLabel('Saved confirmed job')).not.toHaveValue('');
  await scan(page, testInfo, 'gaps-mobile');
  const selected = await page.getByLabel('Saved confirmed job').inputValue();
  expect(selected).not.toBe('');
  await page.getByRole('link', { name: 'Continue to Assessments' }).click();
  await page.getByRole('button', { name: 'Start Python' }).click();
  await expect(page.locator('fieldset')).toHaveCount(5);
  await scan(page, testInfo, 'assessment-mobile');
  // Select by answer text, independent of the shuffled question and answer order.
  for (const answer of [
    'set',
    'Index and item pairs',
    'On each call',
    'except ValueError',
    'None',
  ]) {
    await page.getByRole('radio', { name: answer, exact: true }).check();
  }
  await page.getByRole('button', { name: 'Submit answers' }).click();
  await expect(page.getByRole('heading', { name: 'Python results' })).toBeVisible();
  await expect(page.getByText(/80% · 4 of 5 correct/)).toBeVisible();
  await page.getByRole('link', { name: 'Continue to Learning Roadmap' }).click();
  await expect(page.getByLabel('Target job')).toHaveValue(selected);
  await page.getByRole('button', { name: 'Generate roadmap' }).click();
  await expect(
    page.getByRole('progressbar', { name: 'Completed learning activities' }),
  ).toBeVisible({ timeout: 90000 });
  await page
    .getByRole('combobox', { name: /Status for/ })
    .first()
    .selectOption('completed');
  await expect(page.getByRole('heading', { name: 'Completed activities' })).toBeVisible();
  await scan(page, testInfo, 'roadmap-mobile');
  await page.getByRole('link', { name: 'Continue to Career Simulator' }).click();
  await expect(page.getByLabel('Target job')).toHaveValue(selected);
  await expect(page.getByRole('progressbar', { name: /Current compatibility/ })).toBeVisible({
    timeout: 90000,
  });
  await page.locator('select:has(option[value="reported"])').first().selectOption('reported');
  await page.getByRole('button', { name: 'Simulate improvements' }).click();
  await expect(page.getByRole('progressbar', { name: /Simulated compatibility/ })).toBeVisible({
    timeout: 90000,
  });
  await scan(page, testInfo, 'simulator-mobile');
  await page
    .getByRole('link', { name: 'Explore selected skills in roadmap' })
    .click({ timeout: 90000 });
  await expect(page.getByText('Selected in simulator', { exact: true }).first()).toBeVisible();
  await page.getByRole('button', { name: 'Open navigation' }).click();
  await page
    .getByRole('dialog', { name: 'Navigation' })
    .getByRole('link', { name: 'Dashboard' })
    .click();
  await expect(page.getByText(/1 of .* tasks complete/)).toBeVisible();
  await expect(page.getByText(/of 1 submissions passed/)).toBeVisible();
  await expect(page.getByText('Outdated', { exact: true }).first()).toBeVisible();
  await scan(page, testInfo, 'dashboard-mobile');
  await page.screenshot({ path: testInfo.outputPath('completed-workflow.png'), fullPage: true });
});
