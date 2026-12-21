import { afterEach, describe, expect, it } from 'vitest';
import { api, getHealth, getReadiness } from '../src/services/api';

const originalAdapter = api.defaults.adapter;
afterEach(() => {
  api.defaults.adapter = originalAdapter;
});

describe('health API client', () => {
  it('requests the health route through the configured API base', async () => {
    api.defaults.adapter = async (config) => {
      expect(config.baseURL).toBe('/api/v1/');
      expect(config.url).toBe('health/');
      return {
        data: { status: 'healthy', service: 'CareerCompass API' },
        status: 200,
        statusText: 'OK',
        headers: {},
        config,
      };
    };
    expect((await getHealth()).service).toBe('CareerCompass API');
  });
  it('rejects an HTML fallback or misleading response', async () => {
    api.defaults.adapter = async (config) => ({
      data: '<html>SPA fallback</html>',
      status: 200,
      statusText: 'OK',
      headers: {},
      config,
    });
    await expect(getHealth()).rejects.toThrow('Unexpected health response');
  });
  it('reports a database outage returned by the server', async () => {
    api.defaults.adapter = async (config) => ({
      data: { status: 'unavailable', database: 'postgresql', temporary_fallback: false },
      status: 503,
      statusText: 'Unavailable',
      headers: {},
      config,
    });
    expect((await getReadiness()).status).toBe('unavailable');
  });
});
