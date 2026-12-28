import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { beforeEach, expect, it, vi } from 'vitest';
import { SimulatorPage } from '../src/features/simulator/SimulatorPage';
import { listJobs } from '../src/features/jobs/api';
import { api } from '../src/services/api';

vi.mock('../src/services/api', () => ({ api: { post: vi.fn() } }));
vi.mock('../src/services/auth', () => ({
  errorMessage: () => 'The profile changed. Reload current scores.',
}));
vi.mock('../src/features/jobs/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../src/features/jobs/api')>()),
  listJobs: vi.fn(),
}));

const gaps = [
  { skill_id: 'docker', name: 'Docker', priority: 'required', status: 'partial', strength: 0.5 },
  { skill_id: 'django', name: 'Django', priority: 'required', status: 'missing', strength: 0 },
  { skill_id: 'sql', name: 'SQL', priority: 'preferred', status: 'missing', strength: 0 },
];
const before = {
  score: 25,
  gaps,
  factors: [{ key: 'required', value: 0.25, active_weight: 1, contribution: 25 }],
};
const row = {
  job_id: 'one',
  job_title: 'Developer',
  profile_revision: 7,
  job_revision: 3,
  before,
  after: before,
  delta: 0,
  hypothetical_skills: [],
};
const initial = {
  results: [row],
  mode: 'baseline',
  assessment_skill_ids: ['docker', 'sql'],
  limitations: [],
};
const simulated = {
  ...initial,
  results: [
    {
      ...row,
      delta: 50,
      hypothetical_skills: ['docker', 'django'],
      after: {
        score: 75,
        gaps: gaps.map((gap) => (gap.skill_id === 'sql' ? gap : { ...gap, status: 'matched' })),
        factors: [{ ...before.factors[0], contribution: 75 }],
      },
    },
  ],
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(listJobs).mockResolvedValue([
    { id: 'one', title: 'Developer', requirements_state: 'confirmed' },
    { id: 'two', title: 'Analyst', requirements_state: 'confirmed' },
    { id: 'draft', title: 'Draft', requirements_state: 'draft' },
  ] as never);
  vi.mocked(api.post).mockResolvedValue({ data: initial });
});

async function open() {
  render(
    <MemoryRouter>
      <SimulatorPage />
    </MemoryRouter>,
  );
  await userEvent.selectOptions(await screen.findByLabelText('Target job'), 'one');
  await screen.findByRole('combobox', { name: 'Assumed evidence for Docker' });
}

it('previews both evidence levels together and clears only the hypothetical result', async () => {
  await open();
  expect(screen.queryByRole('option', { name: 'Draft' })).not.toBeInTheDocument();
  expect(
    screen.getByRole('progressbar', { name: 'Current compatibility for Developer' }),
  ).toHaveValue(25);
  vi.mocked(api.post).mockResolvedValueOnce({ data: simulated });
  await userEvent.selectOptions(
    screen.getByLabelText('Assumed evidence for Docker'),
    'demonstrated',
  );
  await userEvent.selectOptions(screen.getByLabelText('Assumed evidence for Django'), 'reported');
  await userEvent.click(screen.getByRole('button', { name: 'Simulate improvements' }));
  expect(await screen.findByText('+50.00')).toBeVisible();
  expect(api.post).toHaveBeenLastCalledWith(
    'simulator/',
    {
      job_ids: ['one'],
      mode: 'auto',
      hypothetical_skill_ids: ['docker', 'django'],
      demonstrated_skill_ids: ['docker'],
      profile_revision: 7,
      job_revisions: { one: 3 },
    },
    { timeout: 90000 },
  );
  expect(
    screen.getByRole('progressbar', { name: 'Simulated compatibility for Developer' }),
  ).toHaveValue(75);
  expect(screen.getByRole('link', { name: 'Explore selected skills in roadmap' })).toHaveAttribute(
    'href',
    '/app/roadmap?job_id=one&skill_id=docker&skill_id=django',
  );
  expect(screen.getByText('Remaining skill gaps')).toBeVisible();
  await userEvent.click(screen.getByRole('button', { name: 'Clear scenario' }));
  expect(screen.queryByText('+50.00')).not.toBeInTheDocument();
  expect(screen.getByLabelText('Assumed evidence for Docker')).toHaveValue('');
  expect(screen.getByRole('button', { name: 'Simulate improvements' })).toBeDisabled();
});

it('compares saved jobs using one mode and displays the fallback explanation', async () => {
  await open();
  const other = { ...row, job_id: 'two', job_title: 'Analyst', job_revision: 5 };
  vi.mocked(api.post).mockResolvedValueOnce({
    data: { ...initial, results: [row, other], limitations: ['Common baseline'] },
  });
  await userEvent.click(screen.getByRole('checkbox', { name: 'Analyst' }));
  expect(await screen.findByText('Common baseline')).toBeVisible();
  expect(
    screen.getByRole('progressbar', { name: 'Current compatibility for Analyst' }),
  ).toBeVisible();
  expect(api.post).toHaveBeenLastCalledWith(
    'simulator/',
    { job_ids: ['one', 'two'], mode: 'auto', hypothetical_skill_ids: [] },
    { timeout: 90000 },
  );
});

it('offers a fresh calculation after stale inputs fail', async () => {
  await open();
  await userEvent.selectOptions(screen.getByLabelText('Assumed evidence for SQL'), 'reported');
  vi.mocked(api.post).mockRejectedValueOnce(new Error());
  await userEvent.click(screen.getByRole('button', { name: 'Simulate improvements' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('profile changed');
  await userEvent.click(screen.getByRole('button', { name: 'Retry' }));
  expect(await screen.findByLabelText('Assumed evidence for SQL')).toHaveValue('');
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
});
