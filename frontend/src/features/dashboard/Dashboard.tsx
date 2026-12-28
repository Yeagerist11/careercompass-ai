import { lazy, Suspense, useCallback, useEffect, useState } from 'react';
import { ArrowRight, ChartNoAxesColumn, FileText, ListChecks, Map, Target } from 'lucide-react';
import { Link, useOutletContext } from 'react-router';

import type { ShellContext } from '../../app/Shell';
import { ErrorState, LoadingState } from '../../components/Feedback';
import { api } from '../../services/api';
import { errorMessage, useAuth } from '../../services/auth';
import { matchModeLabel } from '../jobs/api';
import type { ActualMode, Gap } from '../jobs/api';
import { milestoneProgress } from '../profiles/api';
import { statusLabel } from '../resumes/api';
import type { Resume } from '../resumes/api';

const CompatibilityChart = lazy(() => import('./CompatibilityChart'));

interface JobSummary {
  id: string;
  title: string;
  company: string;
  state: 'confirmed' | 'draft';
  score: number | null;
  mode: ActualMode | null;
  stale: boolean;
  matched_at: string | null;
}
interface DashboardData {
  profile: {
    primary_role: string | null;
    confirmed: boolean;
    personal: boolean;
    education: boolean;
    experience: boolean;
    skill_count: number;
    demonstrated: number;
    reported: number;
    unverified: number;
  } | null;
  latest_resume:
    | (Pick<Resume, 'id' | 'original_name' | 'status' | 'created_at'> & {
        skill_count: number | null;
        checks_passed: number | null;
        checks_total: number | null;
      })
    | null;
  jobs: JobSummary[];
  current_match: JobSummary | null;
  recommended_matches: JobSummary[];
  priority_gaps: (Pick<Gap, 'skill_id' | 'name' | 'priority' | 'status'> & {
    assessed: boolean;
    improvement_points: number;
  })[];
  skills: { matched: number; partial: number; missing: number; demonstrated: number } | null;
  assessment_summary: {
    attempts: number;
    submitted: number;
    passed: number;
    average_score: number | null;
    recent: { skill_name: string; score: number; passed: boolean; submitted_at: string }[];
  };
  roadmaps: {
    job_id: string;
    job_title: string;
    stale: boolean;
    completed: number;
    total: number;
    percent: number | null;
  }[];
}

function nextAction(data: DashboardData) {
  const {
    profile,
    latest_resume: resume,
    jobs,
    current_match: target,
    priority_gaps,
    roadmaps,
  } = data;
  if (!profile)
    return {
      title: 'Start your candidate profile',
      to: '/app/onboarding',
      label: 'Start onboarding',
    };
  if (resume?.status === 'draft' || resume?.status === 'failed' || resume?.status === 'uploaded') {
    return {
      title:
        resume.status === 'draft' ? 'Review your extracted resume' : 'Continue resume analysis',
      to: `/app/resumes?resume_id=${resume.id}`,
      label: 'Open resume',
    };
  }
  if (!profile.confirmed)
    return {
      title: 'Review and confirm your profile for matching',
      to: '/app/profile',
      label: 'Review profile',
    };
  if (!jobs.length)
    return {
      title: 'Add a target job to compare its requirements',
      to: '/app/jobs',
      label: 'Add a job',
    };
  const pending = jobs.find((job) => job.state === 'draft' || job.stale || job.score === null);
  if (pending)
    return {
      title:
        pending.state === 'draft'
          ? `Confirm requirements for ${pending.title}`
          : `Calculate current compatibility for ${pending.title}`,
      to: `/app/jobs?job_id=${pending.id}`,
      label: 'Open job',
    };
  const plan = roadmaps.find((item) => item.job_id === target?.id);
  if (plan?.stale)
    return {
      title: 'Refresh your learning roadmap',
      to: `/app/roadmap?job_id=${plan.job_id}`,
      label: 'Review plan',
    };
  const skill = priority_gaps.find((item) => item.assessed);
  if (skill && !data.assessment_summary.submitted)
    return {
      title: `Check your knowledge of ${skill.name}`,
      to: `/app/assessments?skill_id=${skill.skill_id}&job_id=${target?.id}`,
      label: 'Take assessment',
    };
  if (target && priority_gaps.length && (!plan || plan.completed < plan.total))
    return {
      title: plan ? 'Continue your learning activities' : 'Plan practice for your priority gaps',
      to: `/app/roadmap?job_id=${target.id}`,
      label: plan ? 'Continue learning' : 'Create roadmap',
    };
  if (skill)
    return {
      title: `Review your evidence for ${skill.name}`,
      to: `/app/assessments?skill_id=${skill.skill_id}&job_id=${target?.id}`,
      label: 'Open assessment',
    };
  if (target)
    return {
      title: 'Explore potential improvements for your target job',
      to: `/app/simulator?job_id=${target.id}`,
      label: 'Open simulator',
    };
  return { title: 'Review saved jobs', to: '/app/jobs', label: 'Job Matching' };
}

function JobScores({ data }: { data: DashboardData }) {
  const { jobs, recommended_matches: recommended, current_match: target } = data;
  const visible = [
    ...recommended,
    ...jobs.filter((job) => !recommended.some((item) => item.id === job.id)),
  ];
  return (
    <section className="card profile-section">
      <div className="card-title">
        <ChartNoAxesColumn size={20} aria-hidden="true" />
        <h2>Saved jobs ({jobs.length})</h2>
      </div>
      {!jobs.length && (
        <p className="card-detail">
          Add a job and confirm its requirements to calculate compatibility.
        </p>
      )}
      {target?.mode && recommended.length > 0 && (
        <>
          <h3>Top current matches</h3>
          <p className="card-detail">
            {matchModeLabel(target.mode)} · Compatibility points out of 100
          </p>
          <Suspense fallback={<LoadingState label="Loading chart..." />}>
            <CompatibilityChart recommended={recommended} />
          </Suspense>
        </>
      )}
      <div className="record-list">
        {visible.slice(0, 5).map((job) => (
          <Link key={job.id} className="record-row dashboard-row" to={`/app/jobs?job_id=${job.id}`}>
            <div>
              <h3>{job.title}</h3>
              <p>
                {job.company}
                {job.company && ' · '}
                {job.state === 'draft'
                  ? 'Requirements need review'
                  : job.mode
                    ? matchModeLabel(job.mode)
                    : 'Awaiting match'}
              </p>
            </div>
            {job.score !== null && (
              <div>
                <strong>{job.score.toFixed(2)}</strong>
                {job.stale && <p className="stale-label">Outdated</p>}
              </div>
            )}
          </Link>
        ))}
      </div>
      <Link className="secondary-button" to="/app/jobs">
        {jobs.length ? 'Manage saved jobs' : 'Add a job'}
      </Link>
    </section>
  );
}

function Overview({ data }: { data: DashboardData }) {
  const {
    profile,
    latest_resume: resume,
    current_match: target,
    skills,
    priority_gaps,
    assessment_summary: attempts,
    roadmaps,
  } = data;
  const progress = milestoneProgress({
    personal: !!profile?.personal,
    education: !!profile?.education,
    skills: !!profile?.skill_count,
    experience: !!profile?.experience,
    goals: !!profile?.primary_role,
  });
  const next = nextAction(data);
  const jobQuery = target ? `?job_id=${target.id}` : '';
  return (
    <>
      <section className="card dashboard-next">
        <div>
          <p className="card-detail">Recommended next step</p>
          <h2>{next.title}</h2>
        </div>
        <Link className="primary-button" to={next.to}>
          {next.label}
          <ArrowRight size={17} />
        </Link>
      </section>
      <div className="dashboard-summary">
        <section className="card">
          <h2>Profile completion</h2>
          <p className="summary-value">{progress.percent}%</p>
          <progress aria-label="Profile completion" max={100} value={progress.percent} />
          <p className="card-detail">
            {progress.completed} of 5 milestones ·{' '}
            {profile?.confirmed ? 'Reviewed' : 'Review pending'}
          </p>
        </section>
        <section className="card">
          <h2>Target career role</h2>
          <p className="summary-value">{profile?.primary_role || 'Not selected'}</p>
          <Link className="dashboard-link" to="/app/profile">
            Edit career goals
          </Link>
        </section>
        <section className="card">
          <h2>Recorded skills</h2>
          <p className="summary-value">{profile?.skill_count ?? 0}</p>
          {profile && (
            <p className="card-detail">
              {profile.demonstrated} demonstrated · {profile.reported} reported ·{' '}
              {profile.unverified} unverified
            </p>
          )}
        </section>
      </div>
      <div className="dashboard-grid dashboard-panels">
        <section className="card profile-section">
          <div className="card-title">
            <FileText size={20} aria-hidden="true" />
            <h2>Latest resume</h2>
          </div>
          {resume ? (
            <>
              <h3>{resume.original_name}</h3>
              <p>
                {statusLabel(resume.status)} · {new Date(resume.created_at).toLocaleDateString()}
              </p>
              {resume.skill_count !== null && (
                <p className="card-detail">
                  {resume.skill_count} extracted skills
                  {resume.checks_total !== null &&
                    ` · ${resume.checks_passed} of ${resume.checks_total} quality checks passed`}
                </p>
              )}
            </>
          ) : (
            <p className="card-detail">
              Upload a PDF or DOCX to review extracted skills and profile details.
            </p>
          )}
          <Link
            className="secondary-button"
            to={resume ? `/app/resumes?resume_id=${resume.id}` : '/app/resumes'}
          >
            {resume ? 'Open resume' : 'Analyze a resume'}
          </Link>
        </section>
        <section className="card profile-section">
          <div className="card-title">
            <ListChecks size={20} aria-hidden="true" />
            <h2>Assessment performance</h2>
          </div>
          {attempts.average_score !== null ? (
            <>
              <p>
                <strong>{attempts.average_score.toFixed(1)}%</strong> average · {attempts.passed} of{' '}
                {attempts.submitted} submissions passed
              </p>
              <div className="record-list">
                {attempts.recent.map((item) => (
                  <p key={item.submitted_at}>
                    {item.skill_name} · {item.score}% ·{' '}
                    {item.passed ? 'Passed' : 'Below pass threshold'}
                  </p>
                ))}
              </div>
            </>
          ) : (
            <p className="card-detail">
              {attempts.attempts
                ? 'Resume an assessment to see your results.'
                : 'Take a short assessment to record topic knowledge.'}
            </p>
          )}
          <Link className="secondary-button" to={`/app/assessments${jobQuery}`}>
            Skill Assessments
          </Link>
        </section>
        <JobScores data={data} />
        <section className="card profile-section">
          <div className="card-title">
            <Target size={20} aria-hidden="true" />
            <h2>Priority skill gaps</h2>
          </div>
          {target && skills ? (
            <>
              <h3>
                {target.title} · {target.score?.toFixed(2)} / 100
              </h3>
              <p className="card-detail">
                {skills.matched} matched · {skills.partial} unverified · {skills.missing} missing
              </p>
              {priority_gaps.length ? (
                <div className="record-list">
                  {priority_gaps.map((gap) => (
                    <div key={gap.skill_id} className="record-row">
                      <div>
                        <h3>{gap.name}</h3>
                        <p>
                          {gap.priority} · {gap.status === 'missing' ? 'Missing' : 'Unverified'}
                        </p>
                      </div>
                      {gap.assessed && (
                        <Link
                          className="dashboard-link"
                          to={`/app/assessments?skill_id=${gap.skill_id}&job_id=${target.id}`}
                        >
                          Assess {gap.name}
                        </Link>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p>All requirements have matching evidence.</p>
              )}
              <Link className="secondary-button" to={`/app/gaps${jobQuery}`}>
                View skill gaps
              </Link>
            </>
          ) : (
            <p className="card-detail">
              {data.jobs.some((job) => job.stale)
                ? 'Recalculate outdated matches to see current priorities.'
                : 'Calculate a job match to identify skill gaps.'}
            </p>
          )}
        </section>
        <section className="card profile-section">
          <div className="card-title">
            <Map size={20} aria-hidden="true" />
            <h2>Learning roadmap</h2>
          </div>
          {roadmaps.length ? (
            roadmaps.slice(0, 3).map((plan) => (
              <div key={plan.job_id}>
                <Link className="dashboard-link" to={`/app/roadmap?job_id=${plan.job_id}`}>
                  {plan.job_title}
                </Link>
                {plan.stale && (
                  <p className="stale-label">Outdated plan · Regenerate from a current match</p>
                )}
                {plan.total ? (
                  <>
                    <p>
                      {plan.completed} of {plan.total} tasks complete · {plan.percent}%
                    </p>
                    <progress
                      aria-label={`Learning progress for ${plan.job_title}`}
                      value={plan.completed}
                      max={plan.total}
                    />
                  </>
                ) : (
                  <p>No planned activities.</p>
                )}
              </div>
            ))
          ) : (
            <p className="card-detail">Generate a practice plan from a confirmed job’s gaps.</p>
          )}
          <Link className="secondary-button" to={`/app/roadmap${jobQuery}`}>
            Open roadmap
          </Link>
        </section>
        <section className="card profile-section">
          <h2>Career Simulator</h2>
          <p className="card-detail">
            Compare how hypothetical skill improvements affect compatibility across saved jobs.
          </p>
          <Link className="secondary-button" to={`/app/simulator${jobQuery}`}>
            Explore improvements
          </Link>
        </section>
      </div>
    </>
  );
}

export function Dashboard() {
  const { connection, database, refresh } = useOutletContext<ShellContext>();
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState('');
  const load = useCallback(async (signal?: AbortSignal) => {
    setError('');
    try {
      const response = await api.get<DashboardData>('dashboard/', { signal });
      if (!signal?.aborted) setData(response.data);
    } catch (err) {
      if (!signal?.aborted) setError(errorMessage(err));
    }
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    queueMicrotask(() => {
      if (!controller.signal.aborted) void load(controller.signal);
    });
    return () => controller.abort();
  }, [load]);
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Dashboard</h1>
          <p>Welcome, {user?.display_name}</p>
        </div>
        <Link className="secondary-button" to="/app/profile">
          My Profile
        </Link>
      </header>
      {connection === 'offline' && (
        <ErrorState
          message="The backend could not be reached."
          retry={() => {
            void refresh();
            void load();
          }}
        />
      )}
      {error && connection !== 'offline' ? (
        <ErrorState message={error} retry={() => void load()} />
      ) : data ? (
        <Overview data={data} />
      ) : (
        !error && <LoadingState label="Loading your dashboard…" />
      )}
      <footer className="dashboard-status">
        {connection === 'connected' && <span>CareerCompass API is healthy</span>}
        {database && (
          <>
            <span>{database.status === 'ready' ? 'Database ready' : 'Database unavailable'}</span>
            {database.temporary_fallback && <span>SQLite · temporary local fallback</span>}
          </>
        )}
      </footer>
    </>
  );
}
