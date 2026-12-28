import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { JobPage } from '../src/features/jobs/JobPage';
import { MatchReport } from '../src/features/jobs/MatchReport';
import * as endpoints from '../src/features/jobs/api';
import type { Job, Match } from '../src/features/jobs/api';
import * as profiles from '../src/features/profiles/api';

vi.mock('../src/features/jobs/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../src/features/jobs/api')>()),
  listJobs: vi.fn(),
  saveJob: vi.fn(),
  extractJob: vi.fn(),
  confirmJob: vi.fn(),
  removeJob: vi.fn(),
  calculateMatch: vi.fn(),
  rankJobs: vi.fn(),
  listMatches: vi.fn(),
  matchExplanation: vi.fn(),
}));
vi.mock('../src/features/profiles/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../src/features/profiles/api')>()),
  fetchProfile: vi.fn(),
  fetchRoles: vi.fn(),
  fetchSkills: vi.fn(),
}));
vi.mock('../src/services/auth', () => ({
  errorMessage: (error: unknown) => (error instanceof Error ? error.message : 'Request failed'),
}));

const skill = { id: 'python', slug: 'python', name: 'Python', category: 'language', active: true };
const job: Job = {
  id: 'job1',
  title: 'Synthetic backend',
  company: 'Synthetic Company',
  body: 'Required: Python. Responsibilities: Build services.',
  role_id: null,
  employment_type: 'full_time',
  location: '',
  workplace: 'remote',
  requirements_state: 'confirmed',
  revision: 3,
  requirements: [
    {
      id: 'req1',
      skill_id: skill.id,
      skill,
      priority: 'required',
      confirmed: true,
      source_excerpt: 'Required: Python',
    },
  ],
  min_experience_months: null,
  experience_context: '',
  responsibilities: 'Build services.',
  education: '',
  certifications: '',
  extracted_title: '',
  domain_keywords: [],
  extraction_warnings: [],
  extractor_version: 'job-rules-v1',
  created_at: '2026-12-22T00:00:00Z',
  updated_at: '2026-12-22T00:00:00Z',
};
const second: Job = { ...job, id: 'job2', title: 'Synthetic analyst' };
const match: Match = {
  id: 'match1',
  job_id: job.id,
  job_title: job.title,
  company: job.company,
  score: 75,
  mode: 'baseline',
  semantic_reason: 'model_runtime_unavailable',
  model_revision: '',
  config_version: 'v1',
  taxonomy_version: 'fixture',
  as_of_month: '2026-12-01',
  profile_revision: 2,
  job_revision: 3,
  factors: [
    {
      key: 'required',
      value: 0.75,
      base_weight: 0.55,
      active_weight: 1,
      contribution: 75,
      reason_code: 'distinct_required_evidence',
    },
    {
      key: 'preferred',
      value: null,
      base_weight: 0.15,
      active_weight: 0,
      contribution: 0,
      reason_code: 'no_preferred_skills',
    },
    {
      key: 'semantic',
      value: null,
      base_weight: 0.2,
      active_weight: 0,
      contribution: 0,
      reason_code: 'model_runtime_unavailable',
    },
    {
      key: 'experience',
      value: null,
      base_weight: 0.1,
      active_weight: 0,
      contribution: 0,
      reason_code: 'no_experience_requirement',
    },
  ],
  gaps: [
    {
      skill_id: 'python',
      name: 'Python',
      priority: 'required',
      status: 'matched',
      strength: 0.75,
      evidence_types: ['manual'],
      reason_code: 'reported_or_demonstrated_evidence',
    },
  ],
  experience: {
    value: null,
    required_months: null,
    known_months: null,
    reason: 'no_experience_requirement',
    incomplete: false,
  },
  semantic: { candidate_phrases: 0, job_phrases: 0 },
  limitations: ['Semantic factor unavailable.'],
  stale: false,
  created_at: '2026-12-22T00:00:00Z',
};

function openPage() {
  return render(
    <MemoryRouter>
      <JobPage />
    </MemoryRouter>,
  );
}
async function viewJob() {
  openPage();
  const [button] = await screen.findAllByRole('button', { name: 'View' });
  if (!button) throw new Error('Saved job unavailable');
  await userEvent.click(button);
  await screen.findByRole('heading', { name: 'Review job requirements' });
}

describe('job matching workspace', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(profiles.fetchProfile).mockResolvedValue({
      id: 'p',
      profile_confirmed_at: '2026-12-22T00:00:00Z',
    } as never);
    vi.mocked(profiles.fetchSkills).mockResolvedValue([skill]);
    vi.mocked(profiles.fetchRoles).mockResolvedValue([]);
    vi.mocked(endpoints.listJobs).mockResolvedValue([job, second]);
    vi.mocked(endpoints.listMatches).mockResolvedValue([]);
    vi.mocked(endpoints.saveJob).mockResolvedValue({
      ...job,
      requirements_state: 'draft',
      requirements: [],
      revision: 1,
    });
    vi.mocked(endpoints.extractJob).mockResolvedValue({
      ...job,
      requirements_state: 'draft',
      revision: 2,
      requirements: job.requirements.map((item) => ({
        ...item,
        priority: 'unspecified',
        confirmed: false,
      })),
    });
    vi.mocked(endpoints.confirmJob).mockResolvedValue(job);
    vi.mocked(endpoints.calculateMatch).mockResolvedValue(match);
    vi.mocked(endpoints.rankJobs).mockResolvedValue({
      mode: 'baseline',
      results: [
        match,
        { ...match, id: 'match2', job_id: second.id, job_title: second.title, score: 30 },
      ],
      limitations: ['Common baseline for comparison.'],
    });
    vi.mocked(endpoints.matchExplanation).mockResolvedValue(match);
  });
  it('submits a job and reviews extracted requirements before confirmation', async () => {
    vi.mocked(endpoints.listJobs).mockResolvedValue([]);
    openPage();
    await userEvent.type(await screen.findByLabelText('Job title'), 'Synthetic backend');
    await userEvent.type(screen.getByLabelText('Company'), 'Synthetic Company');
    await userEvent.type(
      screen.getByLabelText('Job description'),
      'Required: Python. Responsibilities: Build services.',
    );
    await userEvent.click(screen.getByRole('button', { name: 'Save and extract requirements' }));
    expect(await screen.findByRole('heading', { name: 'Review job requirements' })).toBeVisible();
    expect(screen.getByRole('button', { name: 'Confirm requirements' })).toBeDisabled();
    await userEvent.selectOptions(screen.getByLabelText('Priority for Python'), 'required');
    await userEvent.click(screen.getByRole('button', { name: 'Confirm requirements' }));
    await waitFor(() =>
      expect(endpoints.confirmJob).toHaveBeenCalledWith(
        expect.objectContaining({ revision: 2 }),
        expect.objectContaining({ requirements: [{ skill_id: 'python', priority: 'required' }] }),
      ),
    );
    expect(await screen.findByText('Job requirements confirmed.')).toBeVisible();
  });
  it('calculates and renders actual returned factor breakdown and fallback disclosure', async () => {
    await viewJob();
    await userEvent.click(screen.getByRole('button', { name: 'Calculate compatibility' }));
    expect(await screen.findByRole('heading', { name: 'Compatibility report' })).toBeVisible();
    expect(screen.getByRole('img', { name: 'Weighted factor contributions chart' })).toBeVisible();
    expect(screen.getByText('75.00 pts')).toBeVisible();
    expect(screen.getByText(/Semantic similarity unavailable in this result/)).toBeVisible();
    expect(endpoints.calculateMatch).toHaveBeenCalledWith(job, 'auto');
  });
  it('invalidates the calculate action while requirements are edited', async () => {
    await viewJob();
    expect(screen.getByRole('button', { name: 'Calculate compatibility' })).toBeEnabled();
    await userEvent.selectOptions(screen.getByLabelText('Priority for Python'), 'preferred');
    expect(screen.getByRole('button', { name: 'Calculate compatibility' })).toBeDisabled();
  });
  it('ranks selected jobs and displays consistent comparison and filters', async () => {
    openPage();
    const group = await screen.findByRole('group', { name: 'Select jobs to compare' });
    await userEvent.click(within(group).getByLabelText('Synthetic backend'));
    await userEvent.click(within(group).getByLabelText('Synthetic analyst'));
    await userEvent.click(screen.getByRole('button', { name: 'Rank selected jobs' }));
    expect(await screen.findByRole('heading', { name: 'Ranked jobs' })).toBeVisible();
    expect(screen.getByText('Common baseline for comparison.')).toBeVisible();
    expect(endpoints.rankJobs).toHaveBeenCalledWith(['job1', 'job2'], 'auto');
    await userEvent.type(screen.getByLabelText('Filter results'), 'analyst');
    expect(screen.getAllByRole('button', { name: 'Open report' })).toHaveLength(1);
  });
  it('shows API calculation failure', async () => {
    vi.mocked(endpoints.calculateMatch).mockRejectedValue(new Error('Review the current profile.'));
    await viewJob();
    await userEvent.click(screen.getByRole('button', { name: 'Calculate compatibility' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Review the current profile.');
  });
  it('displays semantic result with pinned revision and an explicit stale indicator', () => {
    render(
      <MatchReport
        match={{
          ...match,
          mode: 'semantic',
          model_revision: 'c9745ed1d9f207416be6d2e6f8de32d1f16199bf',
          semantic_reason: 'available',
          semantic: { candidate_phrases: 2, job_phrases: 3 },
          stale: true,
        }}
      />,
    );
    expect(screen.getByText('Hybrid · local MiniLM')).toBeVisible();
    expect(screen.getByText(/Outdated result/)).toBeVisible();
    expect(
      screen.getByText(/MiniLM used 2 candidate and 3 job responsibility phrases/),
    ).toBeVisible();
  });
});
