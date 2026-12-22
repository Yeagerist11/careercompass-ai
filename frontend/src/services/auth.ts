import axios from 'axios';
import type { InternalAxiosRequestConfig } from 'axios';
import { useSyncExternalStore } from 'react';
import { api } from './api';

export interface User {
  id: string;
  email: string;
  display_name: string;
  ai_advice_opt_in: boolean;
  ai_consent_at: string | null;
}

interface AuthResponse {
  user: User;
  access: string;
  expires_in: number;
}
interface Snapshot {
  status: 'loading' | 'authenticated' | 'anonymous';
  user: User | null;
  notice: string | null;
}
type AuthConfig = InternalAxiosRequestConfig & { authEpoch?: number; retried?: boolean };

const cookieApi = axios.create({ ...api.defaults });
let accessToken: string | null = null;
let epoch = 0;
let snapshot: Snapshot = { status: 'loading', user: null, notice: null };
let refreshFlight: Promise<AuthResponse> | null = null;
let cookieQueue = Promise.resolve();
const listeners = new Set<() => void>();

function publish(next: Snapshot) {
  snapshot = next;
  listeners.forEach((listener) => listener());
}

function accept(data: AuthResponse, notice: string | null = null) {
  accessToken = data.access;
  publish({ status: 'authenticated', user: data.user, notice });
}

export function clearSession(notice: string | null = null) {
  epoch += 1;
  accessToken = null;
  publish({ status: 'anonymous', user: null, notice });
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useAuth() {
  return useSyncExternalStore(subscribe, () => snapshot);
}

async function csrfHeaders() {
  const { data } = await cookieApi.get<{ csrf_token: string }>('auth/csrf/');
  return { 'X-CSRFToken': data.csrf_token };
}

// The in-tab queue also covers browsers without Web Locks. On supported browsers,
// take the same origin-wide lock before mutating the shared refresh cookie.
function withCookieLock<T>(operation: () => Promise<T>): Promise<T> {
  const run = async (): Promise<T> =>
    navigator.locks
      ? await navigator.locks.request('careercompass-session', operation)
      : await operation();
  const queued = cookieQueue.then(run, run);
  cookieQueue = queued.then(
    () => undefined,
    () => undefined,
  );
  return queued;
}

function refreshSession(): Promise<AuthResponse> {
  if (refreshFlight) return refreshFlight;
  const startingEpoch = epoch;
  const expectedUser = snapshot.user?.id;
  refreshFlight = withCookieLock(async () => {
    if (startingEpoch !== epoch) throw new Error('Session changed');
    const { data } = await cookieApi.post<AuthResponse>(
      'auth/refresh/',
      {},
      { headers: await csrfHeaders() },
    );
    if (startingEpoch !== epoch) throw new Error('Session changed');
    if (expectedUser && data.user.id !== expectedUser) {
      clearSession('The account changed in another tab. Please sign in again.');
      throw new Error('Account changed');
    }
    accept(data);
    return data;
  })
    .catch((error: unknown) => {
      if (startingEpoch === epoch) {
        const notice =
          snapshot.status === 'authenticated'
            ? 'Your session expired. Please sign in again.'
            : null;
        clearSession(notice);
      }
      throw error;
    })
    .finally(() => {
      refreshFlight = null;
    });
  return refreshFlight;
}

export function initializeAuth() {
  if (snapshot.status === 'loading') void refreshSession().catch(() => undefined);
}

async function authenticate(path: 'login' | 'register', body: Record<string, string>) {
  const startingEpoch = ++epoch;
  const data = await withCookieLock(async () => {
    const response = await cookieApi.post<AuthResponse>(`auth/${path}/`, body, {
      headers: await csrfHeaders(),
    });
    return response.data;
  });
  if (startingEpoch === epoch)
    accept(
      data,
      path === 'register' ? 'Account created successfully. Welcome to CareerCompass!' : null,
    );
  return data.user;
}

export const login = (email: string, password: string) =>
  authenticate('login', { email, password });
export const register = (display_name: string, email: string, password: string) =>
  authenticate('register', { display_name, email, password });

export async function logout() {
  await withCookieLock(async () => {
    const headers = await csrfHeaders();
    await cookieApi.post(
      'auth/logout/',
      {},
      {
        headers: { ...headers, ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}) },
      },
    );
    clearSession();
  });
}

export async function updateUserName(display_name: string) {
  const startingEpoch = epoch;
  const { data } = await api.patch<User>('auth/me/', { display_name });
  if (startingEpoch === epoch) publish({ ...snapshot, user: data });
  return data;
}

export async function changePassword(current_password: string, new_password: string) {
  const startingEpoch = epoch;
  await api.post(
    'auth/password/',
    { current_password, new_password },
    { headers: await csrfHeaders() },
  );
  if (startingEpoch === epoch)
    clearSession('Password changed. Please sign in with your new password.');
}

export async function deleteAccount(password: string) {
  const startingEpoch = epoch;
  const response = await api.delete('auth/me/', {
    data: { password },
    headers: await csrfHeaders(),
  });
  if (startingEpoch === epoch)
    clearSession(
      response.status === 202
        ? 'Your account is disabled. Private file cleanup is pending.'
        : 'Your account and profile have been deleted.',
    );
}

api.interceptors.request.use((config: AuthConfig) => {
  config.authEpoch = epoch;
  if (accessToken) config.headers.set('Authorization', `Bearer ${accessToken}`);
  return config;
});

api.interceptors.response.use(undefined, async (error: unknown) => {
  if (!axios.isAxiosError(error)) throw error;
  const config = error.config as AuthConfig | undefined;
  if (
    error.response?.status !== 401 ||
    !config ||
    config.retried ||
    !accessToken ||
    config.authEpoch !== epoch ||
    !config.headers.get('Authorization')
  ) {
    if (error.response?.status === 401 && config?.retried && config.authEpoch === epoch)
      clearSession('Your session expired. Please sign in again.');
    throw error;
  }
  const currentEpoch = epoch;
  config.retried = true;
  // A concurrent response may already have refreshed the token.
  if (config.headers.get('Authorization') === `Bearer ${accessToken}`) await refreshSession();
  if (currentEpoch !== epoch || !accessToken) throw error;
  return api.request(config);
});

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const body = error.response?.data?.error;
    if (body?.fields && Object.keys(body.fields).length) {
      return Object.entries(body.fields)
        .map(
          ([field, messages]) =>
            `${field.replaceAll('_', ' ')}: ${Array.isArray(messages) ? messages.join(' ') : String(messages)}`,
        )
        .join(' ');
    }
    if (typeof body?.message === 'string') return body.message;
    if (!error.response) return 'Unable to reach CareerCompass API. Please try again.';
  }
  return 'The request could not be completed. Please try again.';
}
