import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { beforeEach, expect, it, vi } from 'vitest';
import { RoadmapPage } from '../src/features/roadmaps/RoadmapPage';
import { api } from '../src/services/api';
import { listJobs, listMatches, calculateMatch } from '../src/features/jobs/api';
import { fetchProfile } from '../src/features/profiles/api';

vi.mock('../src/services/api', () => ({ api: { get: vi.fn(), post: vi.fn(), patch: vi.fn() } }));
vi.mock('../src/services/auth', () => ({ errorMessage: () => 'Request failed' }));
vi.mock('../src/features/jobs/api', () => ({
  listJobs: vi.fn(),
  listMatches: vi.fn(),
  calculateMatch: vi.fn(),
}));
vi.mock('../src/features/profiles/api', () => ({ fetchProfile: vi.fn() }));

const task = {
  id: 'task',
  skill_id: 'docker',
  skill_name: 'Docker',
  title: 'Images and containers',
  description: 'Draw a container lifecycle.',
  curated: true,
  week_number: 1,
  day_number: 1,
  estimated_minutes: 30,
  status: 'pending',
  completed_at: null,
};
const plan = {
  id: 'plan',
  job_title: 'Backend',
  hours_per_week: 3,
  preferred_weeks: 2,
  estimated_weeks: 1,
  stale: false,
  tasks: [task],
  gaps: [
    { skill_id: 'docker', priority: 'required', status: 'partial', evidence_types: ['assessment'] },
  ],
  recommendations: [{ skill_id: 'docker', name: 'Docker', reassessment: true }],
  progress: { total: 1, completed: 0, percent: 0 },
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(fetchProfile).mockResolvedValue({ available_hours_per_week: 3 } as never);
  vi.mocked(listJobs).mockResolvedValue([
    { id: 'job', title: 'Backend', requirements_state: 'confirmed' },
    { id: 'draft', title: 'Draft', requirements_state: 'draft' },
  ] as never);
  vi.mocked(listMatches).mockResolvedValue([{ id: 'match', stale: false }] as never);
  vi.mocked(api.get).mockResolvedValue({ data: { results: [] } });
  vi.mocked(api.post).mockResolvedValue({ data: plan });
});

async function open() {
  render(
    <MemoryRouter>
      <RoadmapPage />
    </MemoryRouter>,
  );
  await userEvent.selectOptions(await screen.findByLabelText('Target job'), 'job');
}

it('opens the selected job and highlights simulator skills without changing the roadmap', async () => {
  vi.mocked(api.get).mockResolvedValue({ data: { results: [plan] } });
  render(
    <MemoryRouter initialEntries={['/app/roadmap?job_id=job&skill_id=docker']}>
      <RoadmapPage />
    </MemoryRouter>,
  );
  expect(await screen.findByText('Selected in simulator')).toBeVisible();
  expect(screen.getByLabelText('Target job')).toHaveValue('job');
  expect(screen.getByRole('link', { name: /Reassess Docker/ })).toHaveTextContent(
    'Selected in simulator',
  );
  expect(api.post).not.toHaveBeenCalled();
  expect(api.patch).not.toHaveBeenCalled();
});

it('generates a plan from a current match with the chosen time budget', async () => {
  await open();
  expect(screen.queryByRole('option', { name: 'Draft' })).not.toBeInTheDocument();
  expect(screen.getByLabelText('Study hours per week')).toHaveValue(3);
  await userEvent.type(screen.getByLabelText('Preferred duration in weeks'), '2');
  await userEvent.click(screen.getByRole('button', { name: 'Generate roadmap' }));
  expect(await screen.findByText('Draw a container lifecycle.')).toBeVisible();
  expect(api.post).toHaveBeenCalledWith('roadmaps/generate/', {
    job_id: 'job',
    match_id: 'match',
    hours_per_week: 3,
    preferred_weeks: 2,
  });
  expect(screen.getByRole('link', { name: 'Reassess Docker' })).toHaveAttribute(
    'href',
    '/app/assessments?skill_id=docker&job_id=job',
  );
  expect(calculateMatch).not.toHaveBeenCalled();
});

it('loads saved progress and records completion without updating profile evidence', async () => {
  vi.mocked(api.get).mockResolvedValue({ data: { results: [plan] } });
  vi.mocked(api.patch).mockResolvedValue({
    data: {
      task: { ...task, status: 'completed', completed_at: '2026-12-28T00:00:00Z' },
      progress: { total: 1, completed: 1, percent: 100 },
    },
  });
  await open();
  await userEvent.selectOptions(
    await screen.findByLabelText('Status for Docker · Images and containers'),
    'completed',
  );
  expect(await screen.findByText('Completed activities')).toBeVisible();
  expect(screen.getByRole('progressbar')).toHaveValue(1);
  expect(api.patch).toHaveBeenCalledExactlyOnceWith('roadmaps/plan/tasks/task/', {
    status: 'completed',
  });
  expect(api.post).not.toHaveBeenCalled();
});

it('recalculates stale matches and handles a plan without gaps', async () => {
  vi.mocked(api.get).mockResolvedValue({ data: { results: [{ ...plan, stale: true }] } });
  vi.mocked(listMatches).mockResolvedValue([{ id: 'stale', stale: true }] as never);
  vi.mocked(calculateMatch).mockResolvedValue({ id: 'new' } as never);
  vi.mocked(api.post).mockResolvedValue({
    data: { ...plan, tasks: [], gaps: [], progress: { total: 0, completed: 0, percent: null } },
  });
  await open();
  expect(await screen.findByRole('alert')).toHaveTextContent('outdated match');
  await userEvent.click(screen.getByRole('button', { name: 'Regenerate roadmap' }));
  expect(await screen.findByText(/All requirements have matching evidence/)).toBeVisible();
  expect(api.post).toHaveBeenCalledWith('roadmaps/generate/', {
    job_id: 'job',
    match_id: 'new',
    hours_per_week: 3,
    preferred_weeks: 2,
  });
  expect(screen.queryByRole('progressbar')).not.toBeInTheDocument();
});
