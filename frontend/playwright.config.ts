import { defineConfig } from '@playwright/test';
import { randomBytes } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const backend = fileURLToPath(new URL('../backend/', import.meta.url));
const frontend = fileURLToPath(new URL('./', import.meta.url));
const python =
  process.platform === 'win32' ? '.\\.venv\\Scripts\\python.exe' : './.venv/bin/python';
const origin = 'http://127.0.0.1:5174';
const database = `phase43-e2e-${process.pid}-${randomBytes(4).toString('hex')}.sqlite3`;

export default defineConfig({
  testDir: './e2e',
  reporter: 'list',
  expect: { timeout: 15000 },
  workers: 1,
  retries: 0,
  forbidOnly: Boolean(process.env.CI),
  webServer:
    process.env.PLAYWRIGHT_EXTERNAL_SERVERS === 'true'
      ? undefined
      : [
          {
            command: `${python} -m config.browser_test_server`,
            cwd: backend,
            url: 'http://127.0.0.1:8001/api/v1/health/ready/',
            timeout: 120000,
            reuseExistingServer: false,
            env: {
              DJANGO_SETTINGS_MODULE: 'config.settings.development',
              DATABASE_ENGINE: 'sqlite',
              SQLITE_DATABASE_PATH: database,
              ALLOWED_HOSTS: '127.0.0.1,localhost',
              DJANGO_DEBUG: 'true',
              SEMANTIC_ENABLED: 'false',
              CSRF_TRUSTED_ORIGINS: origin,
              CORS_ALLOWED_ORIGINS: origin,
              DJANGO_SECRET_KEY: randomBytes(48).toString('hex'),
              JWT_SIGNING_KEY: randomBytes(48).toString('hex'),
            },
          },
          {
            command: 'node node_modules/vite/bin/vite.js --port 5174',
            cwd: frontend,
            url: origin,
            timeout: 60000,
            reuseExistingServer: false,
            env: { API_PROXY_TARGET: 'http://127.0.0.1:8001', VITE_API_BASE_URL: '/api/v1/' },
          },
        ],
  use: {
    actionTimeout: 15000,
    baseURL: origin,
    channel: process.env.PLAYWRIGHT_CHANNEL || undefined,
    viewport: { width: 1440, height: 900 },
    trace: 'retain-on-failure',
  },
});
