# CareerCompass AI | Stage 7 release candidate

28 December 2026. Local source release for judging. The [README](../../../README.md) covers Windows setup, synthetic demo and optional model evaluation. The baseline release includes profiles, private resume analysis, matching, skill gaps, assessments, roadmaps, simulation and the personalized dashboard.

## Production runbook

Use a clean host and a dedicated Compose project with fresh volumes. Keep the development environment and test databases separate. Provision a DNS hostname, open TCP 80 and 443 for Caddy, and keep PostgreSQL and Gunicorn private. Use a restricted, ignored .env.production based on [.env.production.example](../../../.env.production.example). Set PUBLIC_HOST to the hostname alone. Generate independent random Django and JWT keys of at least 50 characters and a separate high-entropy database password. Avoid printing resolved configuration. Keep secrets out of Vite variables and logs.

After authorization, run from the source root on the target host.

```sh
docker compose --env-file .env.production -p careercompass-prod -f compose.production.yml config --quiet
docker compose --env-file .env.production -p careercompass-prod -f compose.production.yml build
docker compose --env-file .env.production -p careercompass-prod -f compose.production.yml run --rm backend python manage.py migrate --noinput
docker compose --env-file .env.production -p careercompass-prod -f compose.production.yml run --rm backend python manage.py createcachetable
docker compose --env-file .env.production -p careercompass-prod -f compose.production.yml up -d
```

Only trust forwarded HTTPS and client addresses behind the single controlled proxy. Verify HTTP redirect, TLS renewal, HSTS, secure cookies, CSRF rejection, API readiness, private uploads, deletion and account isolation. Enable subdomain HSTS and preload only after domain review. Use encrypted storage and backups, test restoring the database and resume volumes together, and restrict access to the TLS volume. Use a least-privilege application role before handling real data. The example PostgreSQL bootstrap role has elevated privileges. Pin and scan image digests before rollout. Keep a previous image and pre-migration backup for rollback.

## Hosting options

For a small baseline demo, consider a [Hetzner shared CPU VM](https://www.hetzner.com/cloud/cost-optimized/) with two vCPUs and 4 GB RAM. This keeps storage local and requires operator-managed updates, backups and monitoring. Shared CPU contention can slow parsing and inference. A single VM has no failover.

[Render](https://render.com/pricing) lists a $7/month 512 MB web tier. Add persistent storage and PostgreSQL separately. Route the React build and API through one origin and adapt proxy trust to the actual hop count. Treat 512 MB as a baseline trial only. Avoid ephemeral disk for resumes. For ML, measure peak memory and cold starts with one worker first. Each worker can load its own model. The recorded 16.3-second CPU cold load excludes hosting startup. Budget for more memory and concurrency only after a load test.

## Release gate

Use the local archive for judging while infrastructure remains unverified. Confirm the browser workflow, target PostgreSQL and Docker runtime, TLS, private volume permissions and backups. Resolve or accept the residual risks in the [review](review.md). Confirm public Git email exposure and approve the exact commit before any push. Deployment requires separate approval.
