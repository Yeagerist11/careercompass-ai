# Security and privacy plan

**Status** — Stage 2 proposed controls; verify implementation and threat review during Stages 3–7. Owner must approve external processing and production retention before deployment.

## Trust boundaries and threat model

| Boundary | Threat | Planned control |
| --- | --- | --- |
| Browser → DRF | Credential abuse, JWT replay, CSRF, XSS, forged owner IDs | Same-origin transport, short access lifetime, revocable sessions, explicit CSRF on cookie routes, field allowlists, owner-scoped queries and safe text rendering |
| API → PostgreSQL | Cross-user data, injection, stale writes | Parameterized ORM, strict validation, constraints, locked revisions, least-privilege database account |
| Uploaded files → parser | Archive bombs, malformed files, PDF active content, XXE, path traversal | Allowlist, actual signatures and format checks, resource limits, private randomized storage, constrained subprocess without credentials/network, no active content |
| Career data → ML/AI | Identity leakage, prompt injection, fabricated scores | Local safe features and deterministic score; optional disclosed minimal provider input, schemas and no model tool/write privileges |
| Developer → CI/production | Secret leakage, compromised packages, deployment exposure | Pinned dependencies, isolated environment variables/secrets, reviewed builds, private data storage, explicit publication approval |
| Deletion / backups | Stale data resurrection or incomplete cleanup | Deletion state, retryable cleanup and restore-time suppression of deleted records |

## Authentication and authorization

- Custom Django user uses normalized unique email, Django validators and maintained password hashing. Proposed minimum password length 12; allow passphrases, generic auth error and bounded password input. Register and login issue distinct session IDs.
- Use Simple JWT for signed access/refresh tokens (proposed HS256 with independent randomly generated signing secret, fixed allowed algorithm, issuer/audience and token types). Validate expiration, signature, session ID, user active state and current session on every bearer request. Access lifetime 5 minutes, absolute refresh lifetime 7 days, limited clock leeway. Verify token type on each route. No raw credentials or tokens in logs or persistent frontend storage.
- Refresh is HttpOnly, SameSite=Lax, host-only scoped to /api/v1/auth/, Secure for HTTPS production. Access remains in memory. CSRF bootstrap returns Django masked token and cookie; enforce CSRF and exact trusted origin on login/register/refresh/logout, including DRF views that otherwise exempt CSRF. Use same-origin Vite proxy locally, explicit host allowlist and HTTPS in production. Only HTTP localhost development can omit Secure.
- Session table stores hashed current refresh JTI and expiry. Refresh locks session, rotates JTI and token without extending absolute expiry. Reused prior token revokes affected session. Client singleflight with cross-tab coordination (Web Locks or equivalent) serializes shared-cookie refresh. On network loss/replay/expiry, clear client auth and reauthenticate. Logout clears cookie and revokes session, including currently issued access. Password-confirmed account deletion revokes all sessions. No JWT signing keys in browser.
- Validate owner scope before serializer actions and each nested lookup. UUID opacity is not authorization. Catalog mutations limited to staff-controlled seed or admin operations. User-provided user_id, owner, score, source_type or verified status rejected. Return 404 on foreign private IDs, 401 for failed authentication and 403 for CSRF/role denial. Query filters include owner even for list, analytics, ranking and simulator. Unauthorized attempts cannot alter attempt, profile or file state.

References: [Django CSRF guidance](https://docs.djangoproject.com/en/5.2/howto/csrf/), [Simple JWT documentation](https://django-rest-framework-simplejwt.readthedocs.io/en/latest/).

## Resume upload and processing

- Allow text-based PDF and DOCX only, 5 MiB upload hard cap (proxy streaming body limit plus application exact file-size check; multipart envelope has small allowance). Validate extension, signature, actual PDF structure or DOCX ZIP required parts; disallow encrypted/corrupt files, macro-enabled formats, nested archives and unsafe paths or links. Original filename is normalized display metadata, never a filesystem path. Store binary outside web root in owner-only directory with random key and restrictive permissions.
- Initial resource limits to validate: PDF max 30 pages, extracted text max 100,000 characters, DOCX max 100 ZIP entries and 25 MiB total uncompressed, per-entry bounded streaming/decompression, 10-second parsing wall time and 256 MiB subprocess memory budget. Reject malicious expansion before fully materializing. Never execute PDF scripts, macros, embedded files or follow URL/external relationships; no external XML entity resolution. No OCR in MVP. Avoid logging extracted text or parser exceptions containing file data.
- Parse via separate low-privilege subprocess with only selected input file and bounded output, minimal sanitized environment without keys/database credentials, restricted network access, temporary working directory and OS resource limits. In Linux deployment enforce worker capability/process and memory limits and kill timed-out subprocess tree. Stage 3 must validate actual isolation primitives. Windows native development can run synthetic fixtures with parser prechecks and timeout, while release security tests exercise the Linux container configuration. No arbitrary coding execution in MVP.
- Limit concurrent extraction admission (one per user, initial global maximum two), reject concurrent request with status and retry; recover orphaned extracting state after timeout. Ordinary user sees upload/processing/failure and manual entry. File cleanup failure leaves recoverable deleting record. Test malformed signatures, ZIP traversal/bomb, oversized inputs, truncated PDF and cross-user access. Review parser dependency advisories and malware scanning feasibility before release.

Reference: [OWASP file-upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).

## Data minimization, deletion and audit

Data stays in private PostgreSQL and storage volume with restricted service credentials, encryption at rest on chosen hosting/storage and TLS in transit. Only normalized career-relevant features enter matching. No customer resume text in debug output, errors, MLflow, CI, screenshots or dataset artifacts. Raw parsing text is limited to private analysis storage, discard when no longer needed after confirmation. User can delete individual resume and derived rows; preserve independent entries. Purge all profile match/gap snapshots on resume deletion, invalidate plans and recalculate; generic completed tasks remain. Confirm password before account deletion, immediately disable access, remove private files first through a retryable state then cascade all personal record/session/audit rows.

Proposed retention pending owner/host approval: active documents until user deletion, failed uploads cleaned after 24 hours, deleted data unavailable immediately and cleanup retried within 24 hours target, personal audit event metadata retained up to 30 days, backups encrypted and expire within 30 days. Production needs a restricted pseudonymous deletion-ID ledger (only restore suppression, no content, expire with backups) so restoring a snapshot cannot resurrect deleted users/resumes. Record actual deletion/backups verification and publish the selected policy before release. No content in access logs; allow request ID, route template, HTTP status, timing, event type and outcome. Access to audit data limited, redact headers and query/body values.

## Prompt injection and optional provider

Treat all resume/JD/user text as untrusted. Local rules perform extraction and scoring. Optional AI feature sends only approved minimal canonical skill/gap data and reviewed career context after owner enables provider and user opts in; default off. Fixed versioned instructions, separate data field, no tool calls, no external browsing, no file/database access, no automatic state mutation. Validate output against schema, size/skill ID and plain-text constraints. Treat generated output as untrusted, render escaped, reject arbitrary URLs and unsupported field values. Log provider metadata/errors without request content, time out at proposed 10 seconds and use templates when missing credentials, rejected response or provider failure. Assessments and numeric scores cannot be altered through the provider.

Reference: [OWASP prompt-injection guidance](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).

## Rate limits and browser security

Initial proposed ceilings subject to testing: login 5/min per normalized account and 20/min per trusted client IP, register 3/hour per IP, refresh 30/min per session and IP, uploads 5/hour per user, matching/simulation 10/min per user, assessment start 5/min and submit 10/min per user, general 120/min per user and 60/min unauthenticated/IP. Use DRF throttles backed by shared cache (initial database-backed Django cache for one deployment) plus reverse-proxy request/body/concurrency controls for abusive traffic. Measure burst behavior; application throttling alone is approximate. Trust proxy forwarding headers only from configured proxy. Return 429 Retry-After without leaking identifiers.

Set DEBUG=false in production, host/proxy origins restricted, CSRF middleware and security headers, Content-Security-Policy suited to SPA (no unsafe inline script), clickjacking protection, nosniff and appropriate referrer policy. React escapes untrusted strings, no raw HTML rendering. Private API responses no-store; HTTPS/HSTS after transport verified. No public media URL, no open CORS wildcard. Restrict admin/docs as designed. Database uses separate app role and controlled migration role; no external listener.

## Secrets, fairness, review gates

- .env.example includes names and illustrative placeholders only. Local .env ignored, never commit signing key, DB password, OpenAI key, actual resume or logs. CI secrets remain in configured secret management. Rotate if exposed; revoke affected sessions if signing key compromised.
- Match features exclude protected/identity attributes, preserve unknown vs zero and label evidence sources. No employer/institution prestige weighting. Paired synthetic identity swaps should leave scores unchanged, evaluate role/language coverage, disclose limitations and avoid hiring or eligibility claims.
- Release gate includes cross-user tests for every private route, token replay and logout tests, CSRF, file resource bounds, safe render and prompt-injection test with stub provider, deletion/recovery, dependency review, production Django checks and accessible privacy controls. See [testing strategy](testing-strategy.md). Findings, exceptions and owner review are recorded as actual evidence.
