import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { expect, it, vi } from 'vitest';
import { GapPage } from '../src/features/jobs/GapPage';
import { api } from '../src/services/api';
import { listJobs, listMatches } from '../src/features/jobs/api';

vi.mock('../src/services/api', () => ({ api: { get: vi.fn(), post: vi.fn() } }));
vi.mock('../src/services/auth', () => ({ errorMessage: () => 'Request failed' }));
vi.mock('../src/features/jobs/api', () => ({
  listJobs: vi.fn(),
  listMatches: vi.fn(),
  calculateMatch: vi.fn(),
}));

it('shows evidence, selects missing skills and previews score without profile mutation', async () => {
  vi.mocked(listJobs).mockResolvedValue([
    { id: 'job', title: 'Synthetic job', requirements_state: 'confirmed' },
  ] as never);
  vi.mocked(listMatches).mockResolvedValue([
    { id: 'match', job_title: 'Synthetic job', score: 25, mode: 'baseline', stale: false },
  ] as never);
  vi.mocked(api.get).mockImplementation(async (url) => ({
    data: url.includes('common')
      ? { jobs: 1, results: [] }
      : {
          stale: false,
          results: [
            {
              skill_id: 'skill',
              name: 'Python',
              priority: 'required',
              status: 'partial',
              strength: 0.5,
              evidence_types: ['resume_draft'],
              improvement_points: 25,
            },
          ],
        },
  }));
  vi.mocked(api.post).mockResolvedValue({
    data: { before: 25, after: 50, delta: 25, mode: 'baseline' },
  });
  render(
    <MemoryRouter>
      <GapPage />
    </MemoryRouter>,
  );
  await userEvent.selectOptions(await screen.findByLabelText('Saved confirmed job'), 'job');
  expect(await screen.findByText(/required · Unverified/)).toBeVisible();
  await userEvent.click(screen.getByLabelText('Include Python'));
  await userEvent.click(screen.getByRole('button', { name: 'Preview score improvement' }));
  expect(await screen.findByText('+25.00')).toBeVisible();
  expect(api.post).toHaveBeenCalledExactlyOnceWith('matches/match/gaps/preview/', {
    skill_ids: ['skill'],
  });
});
