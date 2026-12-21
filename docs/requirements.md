# Stage 1 — Project requirements

**Project:** CareerCompass AI  
**Title:** Intelligent Career and Skill-Gap Analysis Platform  
**Tagline:** Understand your skills. Discover your gaps. Build your career.  
**Status:** Stage 1 approved by the owner in the Stage 2 request, 21 December 2026. Detailed design is pending Stage 2 approval.

## 1. Problem statement

Students, new graduates and people seeking a different job often have a resume and a broad career goal but lack a reliable way to connect their existing capabilities with actual job requirements. A keyword comparison alone gives limited insight into what skills matter most, which capabilities are supported by evidence, and what to learn next. Generic career recommendations can be difficult to verify and act upon.

CareerCompass AI should connect resume understanding, transparent role matching, skill evidence, gap analysis and learning progress in one practical workflow. Users should be able to correct inaccurate extraction, understand why a role received its score and explore how acquiring a skill might change readiness.

## 2. Objectives and success criteria

- Turn a supported resume into a useful, editable candidate profile.
- Help users evaluate job descriptions against their skills and experience with an understandable scoring breakdown.
- Prioritize learning actions using required and preferred skill gaps.
- Differentiate claims from demonstrated knowledge, and make assessment results actionable.
- Allow users to explore hypothetical skill improvements without altering their real skill records.
- Provide a usable, accessible and private experience, including meaningful feedback when data or services are missing.
- Build a reproducible and honestly evaluated ML/NLP subsystem, with evidence of Codex use across the lifecycle.

MVP success requires a user to register, enter or upload a profile, evaluate a supplied job description, inspect explanations and skill gaps, complete a supported assessment, record a learning activity and simulate improvement. Each step must use persisted user-owned data where appropriate. A new user must receive helpful empty states, and a resume parse failure must permit manual completion. Evaluation metrics and results will be measured in later stages using a versioned dataset. No accuracy or hiring outcome has been established.

## 3. Target personas

| Persona | Situation and needs | Success scenario |
| --- | --- | --- |
| Student exploring roles | Limited work experience, course and project skills, unsure which role to target | Identifies a realistic role and a short learning plan with practical projects |
| Fresh graduate applying for jobs | Resume, internships or projects, multiple job descriptions, limited feedback | Compares jobs, understands required gaps and tracks preparation |
| Job seeker or career switcher | Transferable experience, new technical requirements, limited study time | Corrects the profile, assesses skills and prioritizes the highest-impact gaps |

All personas may use desktop or mobile. Users should control their career preferences, choose a target role, understand data use and correct or remove their information. Work experience can be zero and education, certifications or projects may be absent.

## 4. Functional requirements and MVP priority

**Core** means proposed one-month release scope. **Stretch** requires completion of the core workflow and passing relevant release checks. **Later** requires an approved follow-up milestone.

| ID | Module | Core / stretch requirements | Later requirements |
| --- | --- | --- | --- |
| FR-01 | Accounts and profiles | Registration, login, logout, JWT access/refresh, profile, education, experience, projects, certifications, preferences and target roles. User can manage and delete their data. | Additional account conveniences and richer profile history |
| FR-02 | Resume analyzer | PDF and DOCX upload, size/type/content validation, text extraction, category-based skills and section detection, suggestions, corrected structured profile. Manual entry on extraction failure. | OCR for scanned documents, more formats and advanced layout analysis |
| FR-03 | Job matching | Enter job-description text manually, extract or let users correct required/preferred skills, compute rule-based and semantic component scores, rank multiple saved descriptions and explain score factors. | Uploaded job descriptions, external job feeds and advanced ranking |
| FR-04 | Skill gaps | Categorize required/preferred skills as matched, partially demonstrated or missing, identify evidence source, prioritize gaps and explain relevant requirements. Visual report. | Expanded competency taxonomies and personalized proficiency benchmarks |
| FR-05 | Skill verification | A small reviewed question bank for selected role skills, objectively scored MCQs and attempt history. Demonstrate assessment coverage and performance in the profile. | Generated assessments, open-ended technical questions, programming assessments in an isolated sandbox |
| FR-06 | Learning roadmap | Gap-prioritized weekly learning plan, daily suggested activities, exercises/project ideas and persisted completion. Update recommendations when the underlying profile or target changes. | Adaptive scheduling, external courses and advanced recommendation ranking |
| FR-07 | Mock interview | Later. Show the module as planned in documentation and omit active interview actions until supported. | Choose technical, HR, resume, project or role-based interview, answer questions, get constructive feedback and inspect history |
| FR-08 | Application tracker | Stretch. Create, edit and delete applications, record company, role, status, interview date and follow-up date. Filter/group by status with a simple board. | Automated reminders, drag-and-drop polish and deeper analytics |
| FR-09 | Simulator | Simulate acquiring selected missing skills, recalculate using the same engine, explain changes and compare saved target roles. Hypothetical skills exist only within simulation. | Multiple persistent scenarios and broader career transitions |
| FR-10 | Dashboard and analytics | Dashboard of current target-role compatibility, evidence/skill distribution, matched/missing skills, user-entered job recommendations, assessment results and roadmap progress. Include tracker summary if the stretch feature ships. | Dedicated analytics module with historical trends, interview and application analytics |
| FR-11 | Navigation and settings | Responsive collapsible sidebar, account/profile settings, theme toggle, descriptive empty/loading/error states and accessible core views. | Sophisticated customization and notifications |

Supported tracker statuses are Saved, Applied, Shortlisted, Interview Scheduled, Rejected and Offer Received. The long-term navigation includes Dashboard, My Profile, Resume Analyzer, Job Matching, Skill-Gap Analysis, Skill Assessments, Learning Roadmap, Mock Interview, Application Tracker, Career Simulator, Analytics and Settings. MVP navigation will expose working modules and identify any planned module clearly if it is shown. Demonstration views must be explicitly labeled.

### Expected matching behavior

The baseline compares normalized job skills and relevant experience with candidate evidence. The semantic approach adds meaning-based similarity between career-relevant text and role requirements. Candidate identity, contact details and protected personal characteristics must be excluded from scoring inputs. Required skills should have greater influence than preferred skills. An absent experience requirement should contribute no penalty, and zero professional experience should be represented accurately.

Scores use a documented, bounded compatibility scale and identify their component contributions, evidence used and unavailable factors. An unavailable semantic model should trigger an explicit baseline result rather than an unexplained score. No result may be characterized as a hiring probability. Stage 2 will define and document exact weights, normalization, handling of missing data, model configurations and evaluation protocol.

Self-reported skills, extracted but unconfirmed claims, assessment-demonstrated skills and hypothetical skills have distinct provenance. An MCQ pass demonstrates performance on the covered assessment topics only. It does not establish professional competence or certification. Skill normalization should account for aliases and ambiguous tokens such as C, R and Go. Where evidence or requirement classification is uncertain, users can correct it.

## 5. Non-functional requirements

Proposed targets below are acceptance goals to validate in later stages, not measured results.

| ID | Area | Requirement / proposed release target |
| --- | --- | --- |
| NFR-01 | Authorization | Every private resource is scoped to the authenticated owner. Tests cover invalid credentials, expired tokens, unauthorized access and cross-user isolation. |
| NFR-02 | Privacy and deletion | Users can remove resumes, associated resume-derived information and their account data. Remove or invalidate dependent scores and embeddings. Preserve independently entered data when a resume alone is removed. Specify backup retention and deletion handling before deployment. |
| NFR-03 | Upload safety | Initial target of 5 MiB per PDF/DOCX. Validate actual document format, reject corrupt, encrypted or unsupported files with clear errors, constrain parser resources and keep documents private. Do not process executable attachments or external document relationships. |
| NFR-04 | Security | Secrets in environment variables, authenticated API, validated input, origin controls, rate limiting, safe handling of rendered user text, privacy-conscious logs and secure production transport. No API keys in frontend code. |
| NFR-05 | AI resilience | Optional provider, structured validated output, timeouts and supported deterministic fallback. Resumes, job text and user answers are data, never prompt instructions. External transmission is disclosed and limited to approved features. |
| NFR-06 | Performance | Initial local development targets on a documented test machine: ordinary profile/CRUD API requests complete within 1 second at the 95th percentile and warm matching within 5 seconds for one typical job. Upload/model-load work has bounded time and visible status. Measure before claiming achievement. |
| NFR-07 | Explainability | Every match includes component scores, matching skill evidence, missing skill list, configuration version and fallback status. Simulation reuses the identical scoring function. |
| NFR-08 | Reproducibility | Version dataset, taxonomy, algorithm configuration and model identifiers. Preserve repeatable evaluation commands and actual MLflow experiment metadata. Use pinned dependencies during setup. |
| NFR-09 | Accessibility | Keyboard usable forms and navigation, visible focus, readable contrast in both themes, text equivalents for key charts and status indicators that are understandable without color. Target core workflows at WCAG 2.2 AA, with actual checks documented. |
| NFR-10 | Responsiveness | Core pages work at mobile and desktop widths, initially checked at 375, 768 and 1440 CSS pixels. Sidebar collapses and charts remain legible. |
| NFR-11 | Reliability and integrity | Handle invalid text, empty profiles/descriptions, repeated requests and unavailable model/provider services explicitly. Use transactions where dependent changes must remain consistent. |
| NFR-12 | Maintainability | Isolate interface, API, domain logic, ML/NLP and provider integration. Document contracts and decisions, keep test fixtures synthetic and use CI for repeatable checks. |
| NFR-13 | Fairness | Exclude protected and identity attributes from score inputs. Evaluate behavior for equivalent career profiles and varying writing styles, and document dataset coverage, limitations and any residual differences. |

## 6. User stories and acceptance criteria

| ID | Story | Acceptance criteria |
| --- | --- | --- |
| US-01 | As a job seeker, I want a secure account and profile so that my career data persists. | Valid registration creates an account, valid login authenticates, access expiry can use the approved refresh flow, logout ends the session according to that flow. Invalid input returns usable errors. Users can create/update their profile, leave optional sections empty and cannot retrieve another user's data. |
| US-02 | As a graduate, I want to upload and correct my resume so that extracted information is reliable. | Supported text-based PDF/DOCX creates a private resume and structured editable draft with technical/soft skills, education, experience, projects and certifications when detectable. Missing sections and suggestions are visible. Edits persist with provenance. Rejected files produce a clear error. A user can delete the resume and invalidate its derived data without deleting independent profile entries. |
| US-03 | As a job seeker, I want to compare descriptions so that I understand suitable jobs. | Given a usable profile and two valid job texts, the user can inspect and correct extracted required/preferred requirements. The system saves both matches, orders by compatibility with deterministic tie handling and displays components and evidence. Scores are bounded and distinguish fallback behavior from semantic evaluation. |
| US-04 | As a student, I want to see the most important gaps so that I know what to learn first. | A known fixture containing matched, partial and missing skills produces the expected categories. Required gaps appear ahead of equally evidenced preferred gaps. Each gap is linked to a requirement and shown in a visual and text-accessible report. Unknown claims remain distinguishable from verified evidence. |
| US-05 | As a learner, I want to demonstrate knowledge so that my profile records evidence of my improvement. | For a supported skill I can answer a reviewed assessment, submit and receive an objective result, with recorded attempt, topics and proficiency evidence. Server-side scoring rejects invalid answers and never exposes correct answers before submission. An unsupported skill receives a clear availability message. |
| US-06 | As a career switcher, I want a learning plan that adapts as my skills improve. | For a target with gaps the plan provides priorities, daily/weekly activities, exercises or project suggestions. Completion survives reload. A changed profile or target refreshes recommendations while preserving completed activity history. A role with no current gaps has an appropriate next-step state. |
| US-07 | As a candidate, I want mock interview practice and feedback so that I can prepare. (Later) | Select a supported interview type, receive questions appropriate to the selected role or resume/project context, submit responses and see constructive feedback and history. If a provider is unavailable, the supported fallback must be explicit. Untrusted text cannot alter system instructions. |
| US-08 | As an applicant, I want to track my applications so that I know upcoming actions. (Stretch) | I can add a company and role, change among all six statuses, set interview and follow-up dates, view grouped records, edit and delete my records. Status counts reflect persisted records and cross-user access fails. Automated reminders are a separate later acceptance milestone. |
| US-09 | As a student, I want to try a hypothetical skill improvement so that I can choose a learning priority. | Selecting missing skills recalculates using the same scoring engine and configuration for the same job. It shows before/after factors and delta, allows comparison with another role, and preserves the actual profile and assessment evidence. Clearing the scenario restores its initial inputs. |
| US-10 | As a user, I want a concise dashboard so that I understand my current progress. | Dashboard reads real available user-owned data for target compatibility, skill gaps, job matches, assessment history and plan progress. Missing data shows actionable empty states. Tracker counts appear when the tracker is implemented. If there is no target, a compatibility score is not invented. |
| US-11 | As a mobile or keyboard user, I want usable controls so that I can complete the same workflow. | Core pages work at the specified widths, navigation is keyboard usable, errors are understandable, themes remain legible and supported charts have accessible textual values. Settings allow a theme change and deletion controls. |
| US-12 | As a privacy-conscious user, I want to control my personal information. | Upload processing enforces ownership and limits, extracting from malicious or malformed input cannot cause unbounded work, secrets do not appear in client assets, and account removal removes personal records according to documented retention policy. Supported fallback works when an AI key is absent. |

## 7. MVP exclusions and release boundary

Postpone generalized dynamic assessments, executing submitted code, all mock interview variants and evaluation, resume OCR, job description file upload, external job sourcing, automatic notifications, richer Kanban interactions and historical analytics. Each is valuable but adds data, evaluation, operational or security work beyond the initial user journey. Core matching and gap analysis, curated verification, roadmap and simulator form the proposed differentiating demonstration.

The tracker is explicitly stretch. If time is limited, ship the verified core workflow and document the tracker for the next increment. The app must remain truthful about readiness, model evaluation and module availability.

## 8. Questions for the next stage

- Confirm initial role coverage and curated assessment topic coverage. Initial proposal is software roles such as frontend, backend and data analyst, subject to the available evaluation material.
- Confirm permitted external AI data use, production storage and deletion/backup policies.
- Validate compatible runtime versions and package choices before selecting or installing dependencies.
- Define the exact scoring configuration, evidence thresholds, evaluation dataset and held-out evaluation criteria.
- Define whether the stretch tracker fits the confirmed timeline and competition rubric.
