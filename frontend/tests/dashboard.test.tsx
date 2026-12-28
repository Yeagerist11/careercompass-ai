import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Outlet, Route, Routes } from 'react-router';
import { beforeEach, expect, it, vi } from 'vitest';
import { Dashboard } from '../src/features/dashboard/Dashboard';
import { api } from '../src/services/api';

vi.mock('../src/services/api', () => ({ api: { get: vi.fn() } }));
vi.mock('../src/services/auth', () => ({
  useAuth: () => ({ user: { display_name: 'Synthetic Candidate' } }),
  errorMessage: () => 'Dashboard unavailable',
}));
vi.mock('recharts', () => ({
  ResponsiveContainer: () => <div data-testid="compatibility-chart" />,
  BarChart: () => null,
  CartesianGrid: () => null,
  Tooltip: () => null,
  XAxis: () => null,
  YAxis: () => null,
  Bar: () => null,
}));

const job = {
  id: 'job',
  title: 'Developer',
  state: 'confirmed',
  score: 64.5,
  mode: 'baseline',
  stale: false,
  company: 'Synthetic Studio',
};
const data = {
  profile: {
    primary_role: 'Backend Developer',
    confirmed: true,
    personal: true,
    education: false,
    experience: true,
    skill_count: 2,
    reported: 1,
    demonstrated: 1,
    unverified: 0,
  },
  latest_resume: {
    id: 'resume',
    status: 'confirmed',
    original_name: 'synthetic.docx',
    created_at: '2026-12-28',
    skill_count: 2,
    checks_passed: 3,
    checks_total: 4,
  },
  jobs: [job],
  current_match: job,
  recommended_matches: [job],
  priority_gaps: [
    { skill_id: 'docker', name: 'Docker', priority: 'required', status: 'missing', assessed: true },
  ],
  skills: { matched: 2, missing: 1, partial: 0, demonstrated: 1 },
  assessment_summary: {
    attempts: 2,
    submitted: 2,
    passed: 1,
    average_score: 70,
    recent: [{ skill_name: 'Python', passed: true, score: 80, submitted_at: '2026-12-28' }],
  },
  roadmaps: [
    { job_id: 'job', job_title: 'Developer', total: 3, completed: 1, percent: 33.3, stale: false },
  ],
};

function renderDashboard() {
  render(
    <MemoryRouter>
      <Routes>
        <Route
          element={
            <Outlet context={{ connection: 'connected', database: null, refresh: vi.fn() }} />
          }
        >
          <Route index element={<Dashboard />} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => vi.resetAllMocks());

it('shows actual scores and evidence and links to the relevant saved records', async () => {
  vi.mocked(api.get).mockResolvedValue({ data });
  renderDashboard();
  expect(await screen.findByText('80%')).toBeVisible();
  expect(screen.getByText('synthetic.docx')).toBeVisible();
  expect(screen.getByText('70.0%')).toBeVisible();
  expect(screen.getByText('64.50')).toBeVisible();
  expect(await screen.findByTestId('compatibility-chart')).toBeInTheDocument();
  expect(screen.getByRole('progressbar', { name: 'Learning progress for Developer' })).toHaveValue(
    1,
  );
  expect(screen.getByRole('link', { name: 'Continue learning' })).toHaveAttribute(
    'href',
    '/app/roadmap?job_id=job',
  );
  expect(screen.getByRole('link', { name: 'Assess Docker' })).toHaveAttribute(
    'href',
    '/app/assessments?skill_id=docker&job_id=job',
  );
  expect(screen.getByRole('link', { name: 'View skill gaps' })).toHaveAttribute(
    'href',
    '/app/gaps?job_id=job',
  );
});

it('labels stale scores and excludes them from the chart and current gaps', async () => {
  vi.mocked(api.get).mockResolvedValue({
    data: {
      ...data,
      jobs: [{ ...job, stale: true }],
      current_match: null,
      recommended_matches: [],
      priority_gaps: [],
      skills: null,
    },
  });
  renderDashboard();
  expect(await screen.findByText('Outdated')).toBeVisible();
  expect(screen.queryByTestId('compatibility-chart')).not.toBeInTheDocument();
  expect(screen.queryByText('Docker')).not.toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Open job' })).toHaveAttribute(
    'href',
    '/app/jobs?job_id=job',
  );
});

it('retries failed dashboard requests', async () => {
  vi.mocked(api.get).mockRejectedValueOnce(new Error()).mockResolvedValueOnce({ data });
  renderDashboard();
  expect(await screen.findByRole('alert')).toHaveTextContent('Dashboard unavailable');
  await userEvent.click(screen.getByRole('button', { name: 'Retry' }));
  expect(await screen.findByText('64.50')).toBeVisible();
});
