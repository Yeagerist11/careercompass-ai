import axios from 'axios';

export interface HealthResponse {
  status: 'healthy';
  service: string;
}

export interface DatabaseReadiness {
  status: 'ready' | 'unavailable';
  database: string;
  temporary_fallback: boolean;
}

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1/',
  timeout: 6000,
  headers: { Accept: 'application/json' },
  withCredentials: true,
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
});

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const { data } = await api.get<HealthResponse>('health/', { signal });
  if (data?.status !== 'healthy' || data.service !== 'CareerCompass API') {
    throw new Error('Unexpected health response');
  }
  return data;
}

export async function getReadiness(signal?: AbortSignal): Promise<DatabaseReadiness> {
  const { data } = await api.get<DatabaseReadiness>('health/ready/', {
    signal,
    validateStatus: (status) => status === 200 || status === 503,
  });
  if (
    !['ready', 'unavailable'].includes(data?.status) ||
    typeof data.database !== 'string' ||
    typeof data.temporary_fallback !== 'boolean'
  ) {
    throw new Error('Unexpected readiness response');
  }
  return data;
}
