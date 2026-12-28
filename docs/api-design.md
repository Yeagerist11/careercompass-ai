# API design — /api/v1/

**Status** — Phase 4.3 adds job management, reviewed requirements, explainable matching, saved snapshots and comparable ranking to the authentication, candidate profile and resume endpoints. Later career modules remain planned. See [Phase 4.3 contract refinements](decisions/0007-explainable-matching.md). All paths are relative to /api/v1/ and include trailing slashes. JSON uses snake_case, UUID strings, ISO 8601 dates/UTC timestamps, numbers for scores and null for unknown. Resume upload uses multipart.

## Shared contracts

- Public = no bearer required, CSRF enforced for browser auth mutations. Session = refresh cookie with valid CSRF header and origin, with logout allowed to clear an expired/missing cookie. Owner = bearer access JWT plus active session; derive profile from request.user, never accept user_id/profile_id from client. All nested resource IDs resolve within that profile and parent. Catalog = bearer session with read-only active published data. A foreign or nonexistent private ID is 404; unauthenticated 401, forbidden action/CSRF 403. Authenticated endpoints use authorization before reading/parsing large bodies.
- Every JSON write accepts only defined writable fields, validates enums/lengths/FKs/date ordering against [database-design.md](database-design.md) and rejects unknown or read-only fields (400). Invalid state, outdated revision, duplicate active attempt or concurrent modification returns 409. Unsupported media 415, excessive content 413, well-formed but unscorable/unsupported content 422, throttled 429 with Retry-After, transient bounded-work failure 503. Unexpected failures return generic 500 with request ID.
- Mutation of profile or its independent child records requires If-Match: "profile:N"; job/requirements mutation uses If-Match: "job:N". Aggregate profile responses include current revision and ETag. Child mutation responses include the updated parent ETag (also for 204); reload the aggregate for the complete current state. Missing required precondition = 428; stale = 409. Lock parent, validate revision and apply change atomically. Resume confirmation also checks analysis_revision. DELETE uses appropriate revision header where applicable. Attempt submissions and task completions are independently idempotent.
- Single objects returned directly. Lists use {count,next,previous,results:[...]} with page and page_size (default 20, max 100), stable secondary ID sort. POST create = 201, ordinary action = 200, delete = 204 or 202 for pending private-file cleanup. Error payload for all rows is {error:{code,message,fields:{field:[message]}},request_id}. Specific error cases in each row supplement the shared rules.
- All tokens/credentials and private results are Cache-Control: no-store. Access token in memory only. Refresh cookie HttpOnly, Secure in HTTPS, SameSite=Lax, path /api/v1/auth/. Browser bootstraps CSRF via GET, sends X-CSRFToken on login/register/refresh/logout. Logout revokes session and clears cookie. Axios retries once after coordinated refresh. See [security.md](security.md).

## Resource schemas

Compact schema names below define response structures. Collections use the list wrapper above. Nullable fields use null. Write fields are enumerated in endpoint rows.

| Schema | JSON fields |
| --- | --- |
| User | id, email, display_name, ai_advice_opt_in, ai_consent_at |
| Auth | user:User, access:string, expires_in:seconds (refresh supplied via Set-Cookie) |
| Profile | id, revision, headline, summary, location_preference, employment_preference, available_hours_per_week, experience_known, profile_confirmed_at, primary_role_id, target_role_ids, education:[Education], experience:[Experience], projects:[Project], certifications:[Certification], skills:[EvidenceSummary] |
| Education | id, institution, qualification, field, start_date, end_date, source_resume_id |
| Experience | id, organization, title, description, start_date, end_date, is_current, source_resume_id |
| Project | id, title, description, url, start_date, end_date, source_resume_id |
| Certification | id, name, issuer, issued_on, expires_on, credential_url, source_resume_id |
| Skill / Role | Skill {id,slug,name,category,active}; Role {id,slug,title,description} |
| EvidenceSummary | skill:Skill, strength:number, status:self_reported/resume_reported/assessment_demonstrated, evidence:[{id,source_type,confirmation_state,proficiency,note,resume_id,attempt_id}], assessment_score:number or null. Group by canonical ID and use maximum strength. The assessment score is the best positive-evidence score. |
| Resume | id, original_name, media_type, size_bytes, status, analysis_revision, error_code, created_at |
| Analysis | resume:Resume, draft:{personal:{name,email,phone,confidence_label?},summary,education:[],experience:[],projects:[],certifications:[],skills:[{skill_id,name,category,source_excerpt,confidence_label}],sections,missing_sections:[],quality:[{key,label,passed,suggestion}],suggestions:[],warnings:[],methodology} or null. Profile includes summary_source_id when imported. |
| Job | id, role_id, title, company, body, employment_type, location, workplace, requirements_state, requirements:[Requirement], min_experience_months, experience_context, responsibilities, education, certifications, extracted_title, domain_keywords, extraction_warnings, extractor_version, revision, created_at, updated_at |
| Requirement | id, skill_id, skill:Skill, priority:required/preferred/unspecified, confirmed, source_excerpt |
| Factor | key:required/preferred/semantic/experience, value:0..1 or null, active_weight:0..1, contribution:0..100, reason_code |
| Gap | skill_id, name, priority, status, strength, priority_rank, evidence_types, rationale |
| Match | id, job_id, job_title, company, profile_revision, job_revision, as_of_month, score:0..100, mode:baseline/semantic, config_version, taxonomy_version, model_revision, semantic_reason, factors:[Factor], gaps:[Gap], experience:{value,required_months,known_months,reason,incomplete}, semantic:{candidate_phrases,job_phrases}, limitations:[text], stale:boolean, created_at |
| Assessment | id, skill_id, title, version, description, question_count, partial_threshold, pass_threshold, duration_minutes |
| Attempt | id, assessment_id, title, status, questions:[{id,prompt,options:[{key,text}],topic}], total_count, created_at, submitted_at, score, passed, correct_count, strength (score fields null and strength zero before submission) |
| AttemptResult | attempt_id, assessment_id, title, score, correct_count, total_count, passed, strength, topic_results:[{topic,correct,total}], evidence:EvidenceSummary or null, profile_revision, questions:[public question with selected_option_key,correct_option_key,is_correct,explanation] |
| Roadmap | id, job_id, job_title, match_id, profile_revision, job_revision, status, stale, generated_at, hours_per_week, preferred_weeks, estimated_weeks, gaps:[Gap], recommendations:[{skill_id,name,priority,reassessment}], tasks:[Task], progress:{completed,total,percent} |
| Task | id, skill_id, skill_name, curated, template_key, title, description, week_number, day_number, position, estimated_minutes, status, completed_at |
| Simulation | job_id, job_title, profile_revision, job_revision, as_of_month, mode, config_version, model_revision, before:{score,factors,gaps,limitations}, after:{score,factors,gaps,limitations}, delta, hypothetical_skills:[skill_id], assumptions:[string] |
| Application | id, job_id, company, title, status, applied_on, interview_at, follow_up_at, notes |
| Dashboard | profile:{revision,primary_role,confirmed,personal,education,experience,skill_count,demonstrated,reported,unverified} or null, latest_resume:{id,original_name,status,created_at,skill_count,checks_passed,checks_total} or null, jobs:[JobSummary], current_match:JobSummary or null, recommended_matches:[JobSummary], priority_gaps:[{skill_id,name,priority,status,assessed,improvement_points}], skills:{matched,partial,missing,demonstrated} or null, assessment_summary:{attempts,submitted,passed,average_score,recent}, roadmaps:[{job_id,job_title,stale,completed,total,percent}] |

## Authentication and catalogs

| Method | URL | Auth | Request | Success response | Validation / specific errors and authorization |
| --- | --- | --- | --- | --- | --- |
| GET | auth/csrf/ | Public | none | 200 {csrf_token} + CSRF cookie | Origin policy; no secrets in token response. |
| POST | auth/register/ | Public + CSRF | {email,password,display_name} | 201 Auth + refresh cookie | Valid normalized email, password validators, unique email (409 generic account error); creates user/session only. |
| POST | auth/login/ | Public + CSRF | {email,password} | 200 Auth + refresh cookie | Invalid credentials/inactive/deleting = generic 401; login throttle, session creation. |
| POST | auth/refresh/ | Session | empty JSON, refresh cookie | 200 Auth + rotated cookie | Signature, type, sid, expiry, current JTI and active user/session; invalid/reused token 401 and revoke compromised session. |
| POST | auth/logout/ | Session or optional Owner | empty JSON, refresh cookie (bearer when available) | 204 + cleared cookie | Revoke matching session if valid, including an available access session when cookie missing; idempotently clear cookie even if missing/expired, enforce CSRF and origin. |
| GET | auth/me/ | Owner | none | 200 User | Current user only. |
| PATCH | auth/me/ | Owner | {display_name?,ai_advice_opt_in?} | 200 User | Current account only. Phase 4.1 allows off and name edit; enabling returns 409 until provider and consent feature are ready. |
| POST | auth/password/ | Owner + CSRF | {current_password,new_password} | 204 + cleared cookie | Recheck current password, validate new password, revoke all sessions; sign in again. |
| DELETE | auth/me/ | Owner + CSRF | {password} | 204 or 202 if private cleanup pending | Re-auth verify password (400), block active extraction (409), disable account/revoke sessions, remove private files and cascade owned rows. Retry pending cleanup using operator recovery command. |
| GET | skills/ | Catalog | query q, category, page | 200 [Skill] | q<=100, valid category; only active catalog. |
| GET | roles/ | Catalog | q, page | 200 [Role] | q<=100, active roles only. |

## Candidate profile

| Method | URL | Auth | Request | Success response | Validation / specific errors and authorization |
| --- | --- | --- | --- | --- | --- |
| POST | profile/ | Owner | {headline?,summary?,location_preference?,employment_preference?,available_hours_per_week?,experience_known?,primary_role_id?,target_role_ids?} | 201 Profile | At most one profile (409); selected active roles; primary among targets; confirm separately. |
| GET | profile/ | Owner | none | 200 Profile | 404 if onboarding incomplete. |
| PATCH | profile/ | Owner | Writable fields from create (partial) | 200 Profile | If-Match; changing relevant inputs clears confirmation only when explicit review needed; revisions advanced. |
| POST | profile/confirm/ | Owner | {experience_known:boolean} | 200 Profile | If-Match, review complete; at least one skill evidence or relevant experience/project; record profile_confirmed_at. |
| GET | profile/education/ | Owner | page | 200 [Education] | Own list. |
| POST | profile/education/ | Owner | {institution,qualification,field?,start_date?,end_date?} | 201 Education | If-Match profile revision, date order, manual provenance. |
| GET/PATCH/DELETE | profile/education/{id}/ | Owner | GET/DELETE none; PATCH create fields partial | 200 Education / 204 | Owner + parent lookup, If-Match on writes, preserve source provenance. |
| GET | profile/experience/ | Owner | page | 200 [Experience] | Own list. |
| POST | profile/experience/ | Owner | {organization,title,description?,start_date?,end_date?,is_current?} | 201 Experience | If-Match, current/end-date and date rules. |
| GET/PATCH/DELETE | profile/experience/{id}/ | Owner | GET/DELETE none; PATCH create fields partial | 200 Experience / 204 | Owner + parent; If-Match on writes. |
| GET | profile/projects/ | Owner | page | 200 [Project] | Own list. |
| POST | profile/projects/ | Owner | {title,description?,url?,start_date?,end_date?} | 201 Project | If-Match, HTTP(S) URL, date order. |
| GET/PATCH/DELETE | profile/projects/{id}/ | Owner | GET/DELETE none; PATCH create fields partial | 200 Project / 204 | Owner + parent, If-Match on writes. |
| GET | profile/certifications/ | Owner | page | 200 [Certification] | Own list. |
| POST | profile/certifications/ | Owner | {name,issuer?,issued_on?,expires_on?,credential_url?} | 201 Certification | If-Match, date order and URL. |
| GET/PATCH/DELETE | profile/certifications/{id}/ | Owner | GET/DELETE none; PATCH create fields partial | 200 Certification / 204 | Owner + parent, If-Match on writes. |
| GET | profile/skills/ | Owner | page | 200 [EvidenceSummary] | Aggregate evidence by canonical skill. |
| POST | profile/skills/ | Owner | {skill_id,proficiency?,note?} | 201 EvidenceSummary | If-Match, active catalog skill, manual source only, proficiency unspecified/beginner/intermediate/advanced is self-declared, duplicate manual claim 409. |
| GET/PATCH/DELETE | profile/skills/{evidence_id}/ | Owner | PATCH {proficiency?,note?}; GET/DELETE none | 200 EvidenceSummary / 204 | If-Match for writes, manual evidence only. Assessment-derived evidence is server-managed. |

### Phase 4.1 example workflow

1. GET `/api/v1/auth/csrf/` and send returned `csrf_token` as the `X-CSRFToken` header with cookies on register/login/refresh/logout/password change/account deletion. Example registration body: `{"email":"candidate@example.invalid","display_name":"Example Candidate","password":"Example-passphrase-2026"}`. Access JWT is returned in JSON, refresh is set only in an HttpOnly cookie. No real token appears in this documentation.
2. GET `/api/v1/roles/?q=Data` with `Authorization: Bearer <access>` and select a returned active role ID. POST `/api/v1/profile/` with `{"headline":"Data science student","summary":"Learning analysis","employment_preference":"remote","available_hours_per_week":5}`. A new profile returns `ETag: "profile:1"`. To select a role pass its ID in both `primary_role_id` and `target_role_ids`.
3. POST `/api/v1/profile/education/` with current `If-Match: "profile:1"` and `{"institution":"Synthetic Institute","qualification":"Computer Science","field":"Data Science"}`. The response contains the education ID and updated ETag. GET profile and use current ETag on later edits or deletions. A stale write returns 409.
4. Choose an active `/api/v1/skills/` catalog ID and POST `/api/v1/profile/skills/` with that `skill_id` and `proficiency: "intermediate"`. Response identifies manual evidence, `status: "self_reported"`, `assessment_score: null`. No assessment-derived evidence or job score is inferred.
5. POST `/api/v1/auth/logout/` with CSRF and cookie. The current access token and refresh session are revoked, and browser cookie is cleared.

## Resume analysis

| Method | URL | Auth | Request | Success response | Validation / specific errors and authorization |
| --- | --- | --- | --- | --- | --- |
| GET | resumes/ | Owner | page | 200 [Resume] | Current profile only. |
| GET | resumes/limits/ | Owner | none | 200 {max_bytes,formats} | Effective upload limit and supported extensions. |
| POST | resumes/ | Owner | multipart {file} | 201 Resume | Configurable maximum up to 5 MiB, verifies extension/signature, private random storage and checksum; full structure validated during extraction. 413/415 invalid file; 20 files per profile. Empty profile created when necessary. |
| POST | resumes/{id}/extract/ | Owner | empty JSON | 200 Analysis | Uploaded/failed/draft/confirmed; no concurrent user extraction (409), two global leased slots, 422 malformed/empty/scanned/encrypted, 503 timeout/busy. Extraction leaves imported profile data until explicit confirmation. |
| GET | resumes/{id}/analysis/ | Owner | none | 200 Analysis | Own resume, state and warnings even failed, draft null if not extracted. No storage key/raw text in response. |
| PATCH | resumes/{id}/analysis/ | Owner | {analysis_revision,personal?,summary?,education?,experience?,projects?,certifications?,skills?:[{skill_id}]} | 200 Analysis | Strict input, active skill IDs, validated corrected record arrays and stale-revision 409; advances analysis revision and recomputes checklist. No profile mutation. |
| POST | resumes/{id}/confirm/ | Owner | {analysis_revision,education:[],experience:[],projects:[],certifications:[],skills:[{skill_id,include:boolean,confirmation_state}],include_summary?,copy_to_manual?:[{kind,index}]} | 200 {profile:Profile,resume:Resume,duplicates_skipped} | If-Match, selected validated records and skills, atomic replacement of this resume's evidence, independent records retained. Selected summary fills blank/same-source summary. Optional independent copies by record kind and index. Identical confirmed revision/payload retry returns current aggregate without advancing revision; changed confirmed payload first requires a new draft revision. |
| DELETE | resumes/{id}/ | Owner | none | 204 or 202 {status:"deleting"} | Lock owner resume/profile, extraction in progress 409, immediately block access, delete file and derived rows, invalidate snapshots. Pending cleanup retryable. |

Example review sequence using an authenticated client: `POST resumes/` with multipart file, `POST resumes/{id}/extract/` with `{}`, then `PATCH resumes/{id}/analysis/` with `{"analysis_revision":1,"summary":"Reviewed synthetic candidate summary"}`. Fetch `GET profile/` for its current ETag. Confirm selected records with `POST resumes/{id}/confirm/` and `If-Match: "profile:1"` using the returned analysis revision and selected actual catalog UUIDs, for example `{"analysis_revision":2,"skills":[],"include_summary":true}`. The response contains persisted profile data and the new ETag. A failed extraction is visible via `GET resumes/{id}/analysis/` and remains retryable.

## Jobs, matching, gaps and simulator

| Method | URL | Auth | Request | Success response | Validation / specific errors and authorization |
| --- | --- | --- | --- | --- | --- |
| GET | jobs/ | Owner | role_id?, page | 200 [Job] | Optional active/owned role filter. |
| POST | jobs/ | Owner | {title,company?,role_id?,body,employment_type?,location?,workplace?} | 201 Job + ETag | Body 20..20000 chars, active role if supplied, new draft. Creates empty profile if necessary; at most 100 saved jobs. |
| GET/PATCH/DELETE | jobs/{id}/ | Owner | GET/DELETE none; PATCH any create field | 200 Job + ETag / 204 | If-Match on writes/deletion; body/title/role change resets extracted requirements and revision. Metadata updates also advance revision and invalidate snapshots. Delete cascades match snapshots. |
| POST | jobs/{id}/extract/ | Owner | empty JSON | 200 Job | If-Match; extract draft, classify with evidence; replace draft, revision change, uncertain items retained as unspecified. |
| PUT | jobs/{id}/requirements/ | Owner | {requirements:[{skill_id,priority}],min_experience_months,experience_context,responsibilities,education?,certifications?} | 200 Job + ETag | If-Match, unique active skills, priority required/preferred only, at least one requirement; positive experience minimum requires reviewed context. |
| POST | jobs/{id}/match/ | Owner | {mode:"auto" or "baseline"} (default auto) | 200 Match | Reviewed eligible profile and confirmed job (422), current revisions and as-of month checked or 409. Auto tries semantic then explicit baseline fallback, cache/reuse by configuration. |
| POST | matches/rank/ | Owner | {job_ids:[UUID],mode?} | 200 {mode,results:[Match],limitations:[]} | 1..10 unique owned confirmed jobs and current profile; same mode/config/as-of month for all, ordered score descending then title/id; use baseline for entire batch if any semantic factor unavailable. |
| GET | matches/ | Owner | job_id?,mode?,current_only?,page | 200 [Match] | Historical results marked stale; scores across modes not ranked together. |
| GET | matches/{id}/ | Owner | none | 200 Match | Owned match, stale flag derived. |
| GET | matches/{id}/explanation/ | Owner | none | 200 Match | Uses immutable snapshot; stale explicitly indicated. Current job title/company are display metadata. |
| GET | matches/{id}/gaps/ | Owner | status?, priority? | 200 {results:[Gap],stale} | Adds classification (matched/missing/unverified) and improvement_points to existing evidence rows. Status accepts unverified as an alias for partial. |
| GET | matches/{id}/gaps/priorities/ | Owner | status?, priority? | 200 {results:[Gap],stale} | Outstanding gaps only, required first then lower strength. |
| POST | matches/{id}/gaps/preview/ | Owner | {skill_ids:[UUID]} | 200 {before,after,delta,mode,factors} | 1–20 distinct missing or unverified skills, hypothetical strength 0.75, current snapshot required (409 if stale). |
| GET | matches/gaps/common/ | Owner | none | 200 {jobs,results} | Current evidence compared with confirmed saved jobs, including required/preferred counts and source jobs. |
| POST | simulator/ | Owner | {job_ids:[UUID],hypothetical_skill_ids:[UUID],demonstrated_skill_ids?:[UUID],mode?,profile_revision?,job_revisions?} | 200 {mode,results:[Simulation],assessment_skill_ids,limitations} | 1..5 unique owned confirmed jobs. Empty skill selection loads current scores. Up to 20 distinct skills, with the demonstrated subset restricted to supported skills below 1.00. Other selections must be missing or partial. Optional revisions bind the comparison to the displayed inputs. No database writes. Changed revisions return 409. |

Example sequence: `POST jobs/` with `{"title":"Synthetic Backend Developer","body":"Required: Python, Django. Responsibilities: Build backend services."}`. Use its ETag for `POST jobs/{id}/extract/` with `{}`; review `requirements` and confirm with `PUT jobs/{id}/requirements/` and the returned ETag, actual catalog skill UUIDs, `min_experience_months:null`, `experience_context:""`, and reviewed `responsibilities`. Confirm the candidate profile through the profile API, then `POST jobs/{id}/match/` with `{"mode":"auto"}`. The response includes actual `mode`, `semantic_reason`, individual factor values/weights/points and evidence. Calling the same endpoint recalculates/reuses the current snapshot; profile/job revisions or month changes make previous snapshots stale. Rank multiple confirmed job IDs via `POST matches/rank/` with the same mode. All private IDs are owner-scoped.

## Assessments, learning and dashboard

| Method | URL | Auth | Request | Success response | Validation / specific errors and authorization |
| --- | --- | --- | --- | --- | --- |
| GET | assessments/ | Authenticated | skill_id?, page | 200 paginated Assessment | Only published active versions. Unsupported skills return empty results. |
| POST | assessments/{id}/start/ | Owner | empty JSON | 201 Attempt or 200 existing | Active reviewed version, freeze IDs and options order; one in-progress per profile/version; no answer key. Expire overdue attempt as configured. |
| GET | assessment-attempts/ | Owner | page | 200 paginated Attempt | Own history, only public question data. |
| GET | assessment-attempts/{id}/ | Owner | none | 200 Attempt | Own attempt, no answer key. |
| POST | assessment-attempts/{id}/submit/ | Owner | {answers:[{question_id,option_key}]} | 200 AttemptResult | Complete unique frozen questions, option keys valid. Row lock, grade server-side, same payload retry returns stored result; altered resubmission 409. In same transaction store evidence and advance profile revision when evidence changes. |
| GET | assessment-attempts/{id}/result/ | Owner | none | 200 AttemptResult | Submitted only, 409 otherwise. No independent client setter for demonstrated skills. |
| POST | roadmaps/generate/ | Owner | {job_id,match_id,hours_per_week?,preferred_weeks?} | 200 Roadmap | Current match for the same job. Hours 1..40, default profile availability or 5. Preferred weeks 1..52 or null for automatic. Missing/partial tasks only. Replanning preserves completed history. Stale match 409. |
| GET | roadmaps/ | Owner | page, job_id? | 200 paginated Roadmap | Owner only, derived stale flag/progress. |
| GET | roadmaps/{id}/ | Owner | none | 200 Roadmap | Includes completed, in-progress and pending tasks. Retired tasks excluded. |
| GET | roadmaps/{id}/progress/ | Owner | none | 200 {completed,total,percent,stale} | Own roadmap, no divide-by-zero (percent null if no actionable tasks). |
| PATCH | roadmaps/{id}/tasks/{task_id}/ | Owner | {status:pending/in_progress/completed} or {completed:boolean} | 200 {task:Task,progress:{completed,total,percent}} | Parent and child owner scoped, retired task 409. Repeat desired state idempotent, completed_at server-generated. |
| GET | dashboard/ | Owner | none | 200 Dashboard | No profile yields onboarding empty state. JobSummary includes id, title, company, state, score, mode, stale and matched_at. Latest saved snapshot per job. Current target prefers the primary role and otherwise the newest current match. Recommendations take up to three current jobs in its scoring mode. Stale scores are historical only. |

## Stretch tracker

| Method | URL | Auth | Request | Success response | Validation / specific errors and authorization |
| --- | --- | --- | --- | --- | --- |
| GET | applications/ | Owner | status?,page | 200 [Application] | Filter approved status values. |
| POST | applications/ | Owner | {job_id?,company,title,status?,applied_on?,interview_at?,follow_up_at?,notes?} | 201 Application | Optional job must be owned, closed statuses, interview date required for scheduled status. |
| GET/PATCH/DELETE | applications/{id}/ | Owner | GET/DELETE none; PATCH create fields partial | 200 Application / 204 | Own record, validate transition fields. |
| GET | applications/summary/ | Owner | none | 200 {counts:{saved,applied,shortlisted,interview_scheduled,rejected,offer_received}} | Counts computed for current user. No automated reminders. |

## Documentation, operational routes and examples

- GET /api/v1/schema/ and /api/v1/docs/ provide generated OpenAPI and interactive Swagger. In production restrict to authorized staff or agreed visibility. GET /api/v1/health/live/ and /api/v1/health/ready/ return minimal {status} (200, 503 unready) without private config. These contain no business data.
- Example partial response from hypothetical case A: {score:76.375, mode:"semantic", factors:[{key:"required",value:0.875,active_weight:0.55,contribution:48.125},{key:"preferred",value:0.75,active_weight:0.15,contribution:11.25},{key:"semantic",value:0.6,active_weight:0.2,contribution:12},{key:"experience",value:0.5,active_weight:0.1,contribution:5}]}. Omitted fields follow Match schema. See worked examples in [scoring-design.md](scoring-design.md) for verified arithmetic.
- For endpoints grouped as GET/PATCH/DELETE, each method has its own OpenAPI operation and appropriate request body, status and precondition. Use stable operation IDs, typed enums, example payloads and contract tests.
