import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { describe, expect, it, vi } from 'vitest';
import { App } from '../src/app/App';
import { ThemeProvider } from '../src/components/ThemeProvider';
import * as healthApi from '../src/services/api';

vi.mock('../src/services/api', () => ({
  api: {
    get: vi.fn().mockResolvedValue({
      data: {
        profile: null,
        latest_resume: null,
        jobs: [],
        current_match: null,
        recommended_matches: [],
        priority_gaps: [],
        skills: null,
        assessment_summary: {
          attempts: 0,
          submitted: 0,
          passed: 0,
          average_score: null,
          recent: [],
        },
        roadmaps: [],
      },
    }),
  },
  getHealth: vi.fn().mockResolvedValue({ status: 'healthy', service: 'CareerCompass API' }),
  getReadiness: vi
    .fn()
    .mockResolvedValue({ status: 'ready', database: 'sqlite', temporary_fallback: true }),
}));

vi.mock('../src/services/auth', () => ({
  useAuth: () => ({
    status: 'authenticated',
    user: { id: 'fixture', email: 'fixture@example.invalid', display_name: 'Fixture Candidate' },
    notice: null,
  }),
  initializeAuth: vi.fn(),
  logout: vi.fn(),
  updateUserName: vi.fn(),
  changePassword: vi.fn(),
  deleteAccount: vi.fn(),
  errorMessage: () => 'Request failed',
  login: vi.fn(),
  register: vi.fn(),
}));

vi.mock('../src/features/profiles/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../src/features/profiles/api')>()),
  fetchProfile: vi.fn().mockResolvedValue(null),
  fetchRoles: vi.fn().mockResolvedValue([]),
  fetchSkills: vi.fn().mockResolvedValue([]),
}));

function renderApp(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ThemeProvider>
        <App />
      </ThemeProvider>
    </MemoryRouter>,
  );
}

describe('workspace shell', () => {
  it('renders the landing page', () => {
    renderApp('/');
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Understand your skills.');
  });
  it('renders the empty dashboard and routes to profile management', async () => {
    renderApp('/app');
    expect(await screen.findByText('CareerCompass API is healthy')).toBeVisible();
    expect(await screen.findByText(/temporary local fallback/)).toBeVisible();
    expect(await screen.findByRole('link', { name: 'Start onboarding' })).toBeVisible();
    expect(screen.queryByRole('link', { name: 'Application Tracker' })).not.toBeInTheDocument();
    await userEvent.click(
      within(screen.getByRole('navigation', { name: 'Main navigation' })).getByRole('link', {
        name: 'My Profile',
      }),
    );
    expect(screen.getByRole('heading', { name: 'My Profile', level: 1 })).toBeVisible();
    expect(
      await screen.findByRole('heading', { name: 'Personal and professional information' }),
    ).toBeVisible();
  });
  it('switches the theme', async () => {
    renderApp('/app');
    await userEvent.click(screen.getByRole('button', { name: 'Switch to dark theme' }));
    expect(document.documentElement).toHaveAttribute('data-theme', 'dark');
    expect(localStorage.getItem('careercompass-theme')).toBe('dark');
  });
  it('displays a real failure state when the API client rejects', async () => {
    vi.mocked(healthApi.getHealth).mockRejectedValueOnce(new Error('connection refused'));
    renderApp('/app');
    expect(await screen.findByRole('alert')).toHaveTextContent('The backend could not be reached.');
    expect(screen.getByText('API offline')).toBeVisible();
  });
});
