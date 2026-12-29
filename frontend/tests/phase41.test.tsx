import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../src/app/App';
import { ThemeProvider } from '../src/components/ThemeProvider';
import { api } from '../src/services/api';
import { clearSession, login, useAuth } from '../src/services/auth';

const fixture = vi.hoisted(() => ({
  cookie: false,
  expired: false,
  failRefresh: false,
  refreshes: 0,
  loginCalls: 0,
  registerCalls: 0,
  profile: null as null | Record<string, unknown>,
}));

vi.mock('../src/services/api', async () => {
  const { default: axios, AxiosError } = await import('axios');
  const user = {
    id: 'fixture-user',
    display_name: 'Synthetic Candidate',
    email: 'synthetic@example.invalid',
    ai_advice_opt_in: false,
    ai_consent_at: null,
  };
  const client = axios.create({
    baseURL: '/api/v1/',
    adapter: async (config) => {
      const response = (data: unknown, status = 200) => ({
        data,
        status,
        statusText: '',
        headers: {},
        config,
      });
      const reject = (status: number, message: string) => {
        throw new AxiosError(
          message,
          undefined,
          config,
          undefined,
          response({ error: { message, fields: {} } }, status),
        );
      };
      const url = config.url;
      if (url === 'auth/csrf/') return response({ csrf_token: 'fixture-csrf' });
      if (url === 'auth/register/') {
        fixture.registerCalls += 1;
        fixture.cookie = true;
        return response({ user, access: 'access-one', expires_in: 300 }, 201);
      }
      if (url === 'auth/login/') {
        fixture.loginCalls += 1;
        const payload = JSON.parse(config.data);
        if (payload.password !== 'Synthetic-password!2026')
          return reject(401, 'Invalid email or password.');
        fixture.cookie = true;
        return response({ user, access: 'access-one', expires_in: 300 });
      }
      if (url === 'auth/refresh/') {
        fixture.refreshes += 1;
        if (!fixture.cookie || fixture.failRefresh) return reject(401, 'Session expired.');
        fixture.expired = false;
        return response({ user, access: 'access-two', expires_in: 300 });
      }
      if (url === 'auth/logout/') {
        fixture.cookie = false;
        return response(null, 204);
      }
      if (fixture.expired) return reject(401, 'Access expired.');
      if (url === 'dashboard/')
        return response({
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
        });
      if (url === 'profile/' && config.method === 'post') {
        const body = JSON.parse(config.data);
        fixture.profile = {
          id: 'profile-fixture',
          revision: 1,
          headline: '',
          summary: '',
          location_preference: '',
          employment_preference: 'unspecified',
          available_hours_per_week: null,
          experience_known: false,
          profile_confirmed_at: null,
          primary_role_id: null,
          target_role_ids: [],
          education: [],
          experience: [],
          projects: [],
          certifications: [],
          skills: [],
          ...body,
        };
        return response(fixture.profile, 201);
      }
      if (url === 'profile/') {
        if (!fixture.profile) return reject(404, 'Profile missing');
        return response(fixture.profile);
      }
      if (url === 'roles/' || url === 'skills/')
        return response({ results: [], count: 0, next: null });
      if (url === 'auth/me/' && config.method === 'patch')
        return response({ ...user, ...JSON.parse(config.data) });
      throw Error(`Unexpected request ${url}`);
    },
  });
  return {
    api: client,
    getHealth: vi.fn().mockResolvedValue({ status: 'healthy', service: 'CareerCompass API' }),
    getReadiness: vi
      .fn()
      .mockResolvedValue({ status: 'ready', database: 'sqlite', temporary_fallback: true }),
  };
});

function renderPath(path: string) {
  function Indicator() {
    return <span data-testid="auth-state">{useAuth().status}</span>;
  }
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ThemeProvider>
        <Indicator />
        <App />
      </ThemeProvider>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  clearSession();
  Object.assign(fixture, {
    cookie: false,
    expired: false,
    failRefresh: false,
    refreshes: 0,
    loginCalls: 0,
    registerCalls: 0,
    profile: null,
  });
});

describe('Phase 4.1 authentication and profile forms', () => {
  it('redirects an unauthenticated protected route to sign in', async () => {
    renderPath('/app/profile');
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeVisible();
  });
  it('validates registration password confirmation before calling API', async () => {
    renderPath('/register');
    await userEvent.type(screen.getByLabelText('Full name'), 'Synthetic Candidate');
    await userEvent.type(screen.getByLabelText('Email address'), 'synthetic@example.invalid');
    await userEvent.type(
      screen.getByLabelText('Password', { exact: true }),
      'Synthetic-password!2026',
    );
    await userEvent.type(
      screen.getByLabelText('Confirm password', { exact: true }),
      'Different-password!2026',
    );
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Passwords do not match.');
    expect(fixture.registerCalls).toBe(0);
  });
  it('registers successfully and submits onboarding personal details', async () => {
    renderPath('/register');
    await userEvent.type(screen.getByLabelText('Full name'), 'Synthetic Candidate');
    await userEvent.type(screen.getByLabelText('Email address'), 'synthetic@example.invalid');
    const password = screen.getByLabelText('Password', { exact: true });
    const confirm = screen.getByLabelText('Confirm password', { exact: true });
    expect(password).toHaveAttribute('minlength', '8');
    expect(confirm).toHaveAttribute('minlength', '8');
    await userEvent.type(password, 'Q7!pL2xZ');
    await userEvent.type(confirm, 'Q7!pL2xZ');
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(
      await screen.findByRole('heading', { name: 'Build your candidate profile' }),
    ).toBeVisible();
    expect(
      screen.getByText('Account created successfully. Welcome to CareerCompass!'),
    ).toBeVisible();
    await userEvent.type(await screen.findByLabelText('Professional headline'), 'Data analyst');
    await userEvent.type(screen.getByLabelText('Professional summary'), 'Learning data analysis.');
    await userEvent.click(screen.getByRole('button', { name: 'Save and continue' }));
    await waitFor(() => expect(fixture.profile?.headline).toBe('Data analyst'));
    expect(await screen.findByRole('button', { name: 'Add education' })).toBeVisible();
    expect(localStorage.getItem('access')).toBeNull();
  });
  it('displays real credential errors and signs in with valid credentials', async () => {
    renderPath('/login');
    await userEvent.type(screen.getByLabelText('Email address'), 'invalid-email');
    await userEvent.type(screen.getByLabelText('Password', { exact: true }), 'wrong');
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(fixture.loginCalls).toBe(0);
    await userEvent.clear(screen.getByLabelText('Email address'));
    await userEvent.type(screen.getByLabelText('Email address'), 'synthetic@example.invalid');
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.');
    await userEvent.clear(screen.getByLabelText('Password', { exact: true }));
    await userEvent.type(
      screen.getByLabelText('Password', { exact: true }),
      'Synthetic-password!2026',
    );
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeVisible();
  });
  it('coordinates concurrent expired access requests with one refresh', async () => {
    await login('synthetic@example.invalid', 'Synthetic-password!2026');
    fixture.expired = true;
    const [first, second] = await Promise.all([api.get('roles/'), api.get('skills/')]);
    expect(first.status).toBe(200);
    expect(second.status).toBe(200);
    expect(fixture.refreshes).toBe(1);
  });
  it('redirects after refresh fails and does not loop', async () => {
    await login('synthetic@example.invalid', 'Synthetic-password!2026');
    fixture.expired = true;
    fixture.failRefresh = true;
    renderPath('/app/profile');
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeVisible();
    expect(await screen.findByText('Your session expired. Please sign in again.')).toBeVisible();
    expect(fixture.refreshes).toBe(1);
  });
});
