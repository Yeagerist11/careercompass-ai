# Frontend design plan

**Status** — Phase 4.2 adds the functional Resume Analyzer with drag/drop and file chooser, upload/processing status, resume history, document checklist, extracted evidence, editable and selectable candidate information, prioritized suggestions and confirmed profile synchronization. Profile displays resume-reported evidence separately from manual and demonstrated evidence. The light/dark design system and responsive shell remain in use; later module pages remain planned. See the [observed screenshots](evidence/04-build/phase-4.2-resume-analyzer/verification.md), [wireframes](diagrams/wireframes.md) and [workflow diagram](diagrams/application-workflows.md).

## Design direction

CareerCompass AI should feel like a focused career workspace. Use a compact sidebar, readable editorial titles, white/surface cards, fine borders, a restrained teal accent and actionable skill information. Avoid gradients, decorative metrics, excessive animations and crowded dashboard cards. Landing page illustrates the real workflow with clearly identified examples and opens registration or sign-in. Use chart titles and units with a text view of every meaningful value.

## Routes and navigation

| Route | Page / action | Primary workflow |
| --- | --- | --- |
| / | Landing | Understand service, see steps, get started |
| /login, /register | Authentication | Validate fields, establish session, route to onboarding or previous allowed path |
| /app | Dashboard | See current readiness, evidence, priority gaps, matched roles and progress |
| /app/profile | My Profile | Edit education, experience, projects, certifications, skills and target roles; confirm review |
| /app/resumes | Resume Analyzer | Upload, extract, inspect warnings, correct selected fields, confirm or delete |
| /app/jobs | Job Matching | Enter description, extract/confirm requirements, compare saved jobs |
| /app/jobs/:jobId | Role match detail | Inspect compatibility factors and evidence, navigate to gaps |
| /app/gaps/:matchId | Skill-Gap Analysis | Required/preferred tabs, matched/partial/missing, assessment and roadmap actions |
| /app/assessments | Skill Assessments | Supported skill filters, start/resume quiz, results/history |
| /app/assessments/:attemptId | Assessment | Answer, review, submit and read evidence/result |
| /app/roadmap | Learning Roadmap | Choose target, generate from match, day/week tasks, replan and progress |
| /app/simulator | Career Simulator | Select roles and missing skills, compare score and factors, reset |
| /app/settings | Settings | Theme, session, data controls and provider opt-in if approved |
| /app/applications | Application Tracker (stretch) | Group/filter applications, dates/status management |

Authenticated pages share vertical navigation ordered Dashboard, My Profile, Resume Analyzer, Job Matching, Skill-Gap Analysis, Skill Assessments, Learning Roadmap, Career Simulator and Settings. Skill-gap navigation without a match ID opens a current-job selector or empty state. Tracker appears between roadmap and simulator once implemented. Mock Interview and dedicated Analytics are planned after MVP, while dashboard provides the approved analytics summary. Use meaningful page titles/breadcrumbs and no dead action links. Unauthenticated protected routes redirect to login with validated local return path. Missing profile directs to onboarding and preserves manual and resume paths.

## Layout and tokens

| Token | Light | Dark | Usage |
| --- | --- | --- | --- |
| Canvas | #F5F7F8 | #101820 | Page background |
| Surface | #FFFFFF | #18242E | Cards and navigation |
| Text | #172D36 | #F2F6F7 | Main typography |
| Muted text | #52646D | #B5C5CD | Secondary readable labels |
| Primary fill | #0D6D61 | #5EEAD4 | Primary actions and selected items |
| On primary | #FFFFFF | #10221F | Button text |
| Interactive border | #71868C | #8EA4AE | Input boundaries and focus contrast |
| Decorative border | #DCE5E7 | #354650 | Card separation |
| Success text | #176943 | #93E3AC | Demonstrated / completed |
| Warning text | #8B4C0C | #F7CC83 | Partial / unknown |
| Danger text | #A42D37 | #FDA4AF | Missing / validation / deletion |
| Focus | #126C98 | #90CDF5 | Visible outline with offset |

Use system UI sans-serif (Segoe UI on Windows, system-ui elsewhere) and tabular numerals for score and progress. Heading 30/36 desktop, 24/30 mobile; section title 20/28; body 16/24; supporting labels 14/20. Spacing scale 4,8,12,16,24,32,48 px; cards radius 12, controls 8, subtle 1px borders. Use 44px primary touch-control target. Contrast tests confirm token pairs against actual backgrounds and interactive states during implementation. Theme choice locally persists without sensitive data, supports system preference and manual override. Use subtle 150–200ms transitions with reduced-motion preference honored.

Desktop (>=1024px) uses a collapsible 240px sidebar (72px icon mode with accessible labels) and main content max width 1280px. Tablet shows compact navigation and two columns where space permits. Mobile (375px target) uses drawer with focus trapping, single-column content, sticky page actions when appropriate and responsive tables transformed into labeled cards. Keep no horizontal overflow for normal forms, except accessible scrollable complex chart tables.

## Reusable components

| Component | Behavior |
| --- | --- |
| AppShell, Sidebar, MobileNav, Header | Current route, keyboard accessible collapse/drawer, theme and profile menu |
| PageHeader, SectionCard, Button, FormField, Select, Badge | Consistent interactive states, labels/errors, focus and size |
| StatusBadge, EvidenceBadge | Text + icon for matched/partial/missing, reported/retained/assessed, stale and fallback labels |
| FileDropzone, ProgressStatus | Native file picker alternative, size/type hints, processing/refusal/retry, user-controlled confirm |
| EditableRequirementList, ProfileSectionEditor | Inline labels and explicit save, revision conflict recovery, accessible correct/retain/remove actions |
| ScoreCard, FactorBar, SkillGapTable | Score out of 100, mode, effective weights, contributions, missing evidence and text equivalents |
| ChartPanel, ProgressRing, SkillDistribution | Recharts for comparison and distribution only, accessible data table, avoid color-only information |
| AssessmentQuestion, StepIndicator, AttemptResults | Radios, question navigation, unanswered count, submit confirmation and topic-level feedback |
| RoadmapTask, WeekGroup | Daily/weekly plan, task checkbox with persisted status and pending state, completed history |
| Skeleton, EmptyState, ErrorNotice, ConfirmDialog | Accessible status announcements, retry, useful next action. Dialog restores focus. |

Use controlled local form state plus small auth/theme contexts and Axios services. No global state library required for MVP. Keep server-provided scores authoritative and use typed DTOs from API design. Inflight requests cancelled on navigation where safe, mutation buttons disable during submission, validation errors mapped to fields, no optimistic skill assessment or score mutation.

## Page-level states

| Page | Loading | Empty / next action | Failure / recovery |
| --- | --- | --- | --- |
| Landing/auth | Button progress and inline credentials status | New visitor gets clear register/sign-in | Generic login failure, field validation, retry throttling message |
| Dashboard | Skeleton layout | Create/review profile, choose target, add first job | Retry aggregate request, show prior result as stale only if labeled |
| Profile | Skeleton sections | Start manual or resume import | Show validation and 409 reload/merge prompt preserving unsaved local edits |
| Resume | Upload/extract phase indicator | Drop or browse PDF/DOCX | Invalid file, scan/manual fallback, timeouts, retry, storage cleanup pending |
| Jobs | Extract/match progress | Paste job text | Unsupported/unclear requirements prompt edit; baseline fallback badge |
| Gaps | Skeleton table | All matched or select current role | Stale result requires recalculation; show no evidence vs partial with reasons |
| Assessments | Load/submit status | Unsupported skill message; choose available test | Retry safe submission and handle expired attempt, show prior results |
| Roadmap | Generating/replanning | No gaps or select valid match | Stale match prompt recalc; failure preserves completed tasks |
| Simulator | Inflight comparison, disable duplicate submit | Select job and hypothetical skills | Invalid/stale inputs, retry; baseline badge if common fallback |
| Settings | Saving/deleting status | Theme/system default | Confirm deletion, generic failure and pending cleanup messages |
| Tracker (stretch) | List/board skeleton | Add application | Inline validation and retry state change |

## Accessibility and acceptance

Target WCAG 2.2 AA for core journey. Semantic landmarks (nav/main), h1 page, associated labels, keyboard reachability, visible focus ring, radio grouping, ARIA live status for extraction/matching and meaningful error text. Contrast target 4.5:1 normal text, 3:1 large text and key control indicators, check light/dark/disabled/hover. Use native buttons and form controls, no clickable generic divs. Charts include descriptive titles, units, textual table and keyboard-accessible filters. Test 375, 768 and 1440px, keyboard-only workflow, 200% zoom, reduced motion and screen reader smoke. Never imply actual hiring probability; show score mode and explanation links beside readiness. All example content in landing or wireframes is labeled illustrative.
