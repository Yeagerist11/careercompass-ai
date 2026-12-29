# Operational checks

Use a trusted HTTPS origin. Probe from outside the service every minute with a five-second timeout. Record only timestamps, endpoint names, status, latency and release revision.

```sh
curl --fail --silent --show-error --max-time 5 "$ORIGIN/api/v1/health/live/"
curl --fail --silent --show-error --max-time 5 "$ORIGIN/api/v1/health/ready/"
```

| Signal | Expected | Response |
| --- | --- | --- |
| Live | HTTP 200 and healthy | Check Caddy, Gunicorn and network connectivity. |
| Ready | HTTP 200, ready, postgresql, temporary_fallback false | Check PostgreSQL connectivity, volume space and migrations. A 503 means DB access failed. |
| Web | HTTP 200 and React root, then a successful synthetic sign-in | Check static assets, API routing, HTTPS and CSRF configuration. |
| Parser and matching | Monitor duration, errors, timeout and fallback counts | Investigate storage, CPU and worker pressure. Verify the optional model only when enabled. |

Alert after three consecutive failed probes. Check disk usage and backup completion daily. Test database and private-volume restores together. Review TLS expiry, 5xx rates, worker memory and slow requests. Keep tokens, query strings, user identifiers, resume contents and request bodies out of logs. Readiness runs SELECT 1 and cannot verify storage, migrations or model availability. The Docker smoke checks write access separately. Alerting and live monitoring require a configured host.
