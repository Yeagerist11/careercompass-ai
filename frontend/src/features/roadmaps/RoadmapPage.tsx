import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { EmptyState, ErrorState, LoadingState } from '../../components/Feedback';
import { api } from '../../services/api';
import { errorMessage } from '../../services/auth';
import { calculateMatch, listJobs, listMatches } from '../jobs/api';
import type { Gap, Job } from '../jobs/api';
import { fetchProfile } from '../profiles/api';

type Status = 'pending' | 'in_progress' | 'completed';
interface Task {
  id: string;
  skill_id: string;
  skill_name: string;
  curated: boolean;
  title: string;
  description: string;
  week_number: number;
  day_number: number;
  estimated_minutes: number;
  status: Status;
  completed_at: string | null;
}
interface Roadmap {
  id: string;
  job_title: string;
  hours_per_week: number;
  preferred_weeks: number | null;
  estimated_weeks: number;
  stale: boolean;
  gaps: Gap[];
  tasks: Task[];
  progress: { total: number; completed: number; percent: number | null };
  recommendations: { skill_id: string; name: string; reassessment: boolean }[];
}

function TaskList({
  plan,
  busy,
  update,
  focusSkills,
}: {
  plan: Roadmap;
  busy: boolean;
  update: (task: Task, status: Status) => void;
  focusSkills: string[];
}) {
  const remaining = plan.tasks.filter((task) => task.status !== 'completed');
  const completed = plan.tasks.filter((task) => task.status === 'completed');
  const weeks = Array.from(new Set(remaining.map((task) => task.week_number)));
  function activity(task: Task) {
    const gap = plan.gaps.find((item) => item.skill_id === task.skill_id);
    return (
      <article className="record-row" key={task.id}>
        <div>
          <h3>
            {task.skill_name} · {task.title}
          </h3>
          {focusSkills.includes(task.skill_id) && (
            <span className="evidence-badge">Selected in simulator</span>
          )}
          <p>
            {task.completed_at
              ? `Completed ${new Date(task.completed_at).toLocaleDateString()}`
              : `Day ${task.day_number}`}{' '}
            · Estimated {task.estimated_minutes} min
          </p>
          {gap && (
            <p>
              {gap.priority} ·{' '}
              {gap.status === 'missing'
                ? 'Missing'
                : gap.evidence_types.includes('assessment')
                  ? 'Partial assessment evidence'
                  : 'Unverified evidence'}
            </p>
          )}
          {!task.curated && <p>General practice template</p>}
          <p>{task.description}</p>
        </div>
        <label className="form-field">
          Status
          <select
            aria-label={`Status for ${task.skill_name} · ${task.title}`}
            value={task.status}
            disabled={busy}
            onChange={(event) => update(task, event.target.value as Status)}
          >
            <option value="pending">Pending</option>
            <option value="in_progress">In progress</option>
            <option value="completed">Completed</option>
          </select>
        </label>
      </article>
    );
  }
  return (
    <>
      {weeks.map((week) => {
        const tasks = remaining.filter((task) => task.week_number === week);
        const minutes = tasks.reduce((total, task) => total + task.estimated_minutes, 0);
        return (
          <section key={week} className="card profile-section">
            <h2>
              Week {week} · Estimated {minutes} min remaining
            </h2>
            <div className="record-list">{tasks.map(activity)}</div>
          </section>
        );
      })}
      {completed.length > 0 && (
        <section className="card profile-section">
          <h2>Completed activities</h2>
          <div className="record-list">{completed.map(activity)}</div>
        </section>
      )}
    </>
  );
}

export function RoadmapPage() {
  const [params] = useSearchParams();
  const target = params.get('job_id');
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobId, setJobId] = useState('');
  const [defaultHours, setDefaultHours] = useState(5);
  const [hours, setHours] = useState('5');
  const [weeks, setWeeks] = useState('');
  const [plan, setPlan] = useState<Roadmap | null>(null);
  const [busy, setBusy] = useState('Loading saved jobs…');
  const [error, setError] = useState('');

  const run = useCallback(async (label: string, action: () => Promise<void>) => {
    setError('');
    setBusy(label);
    try {
      await action();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy('');
    }
  }, []);

  const loadPlan = useCallback(async (id: string, available: number) => {
    setJobId(id);
    setPlan(null);
    setHours(String(available));
    setWeeks('');
    if (!id) return;
    const { data } = await api.get<{ results: Roadmap[] }>('roadmaps/', { params: { job_id: id } });
    const saved = data.results[0];
    if (saved) {
      setPlan(saved);
      setHours(String(saved.hours_per_week));
      setWeeks(saved.preferred_weeks ? String(saved.preferred_weeks) : '');
    }
  }, []);

  const load = useCallback(
    () =>
      run('Loading saved jobs…', async () => {
        const [items, profile] = await Promise.all([listJobs(), fetchProfile()]);
        const available = profile?.available_hours_per_week ?? 5;
        setDefaultHours(available);
        const confirmed = items.filter((job) => job.requirements_state === 'confirmed');
        setJobs(confirmed);
        await loadPlan(confirmed.find((job) => job.id === target)?.id ?? '', available);
      }),
    [run, loadPlan, target],
  );

  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load]);

  function choose(id: string) {
    void run('Loading your roadmap…', () => loadPlan(id, defaultHours));
  }

  const focusSkills = jobId && jobId === target ? params.getAll('skill_id') : [];

  function generate() {
    const job = jobs.find((item) => item.id === jobId);
    if (!job) return;
    void run('Planning activities from current skill gaps…', async () => {
      const matches = await listMatches(job);
      const match = matches.find((item) => !item.stale) ?? (await calculateMatch(job, 'baseline'));
      const { data } = await api.post<Roadmap>('roadmaps/generate/', {
        job_id: job.id,
        match_id: match.id,
        hours_per_week: Number(hours),
        preferred_weeks: weeks ? Number(weeks) : null,
      });
      setPlan(data);
    });
  }

  function update(task: Task, status: Status) {
    if (!plan) return;
    void run('Saving activity status…', async () => {
      const { data } = await api.patch<{ task: Task; progress: Roadmap['progress'] }>(
        `roadmaps/${plan.id}/tasks/${task.id}/`,
        { status },
      );
      const tasks = plan.tasks.map((row) => (row.id === task.id ? data.task : row));
      const estimated_weeks = Math.max(
        0,
        ...tasks.filter((row) => row.status !== 'completed').map((row) => row.week_number),
      );
      setPlan({ ...plan, progress: data.progress, tasks, estimated_weeks });
    });
  }

  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Learning Roadmap</h1>
          <p>
            Practice required skills first, starting with prerequisites. Completing activities
            records progress. Skill evidence comes from your profile and assessments.
          </p>
        </div>
        <Link
          className="secondary-button"
          to={jobId ? `/app/simulator?job_id=${jobId}` : '/app/simulator'}
        >
          Continue to Career Simulator
        </Link>
      </header>
      {busy && <LoadingState label={busy} />}
      {focusSkills.length > 0 && (
        <p className="notice">
          Simulator selections highlight matching activities and assessment links. Generate a
          roadmap to see all current gaps for this job.
        </p>
      )}
      {error && <ErrorState message={error} retry={() => (jobId ? choose(jobId) : void load())} />}
      {jobs.length ? (
        <form
          className="card profile-section form-stack"
          onSubmit={(event) => {
            event.preventDefault();
            if (!busy) generate();
          }}
        >
          <label className="form-field">
            Target job
            <select
              value={jobId}
              required
              disabled={!!busy}
              onChange={(event) => choose(event.target.value)}
            >
              <option value="">Select a confirmed job</option>
              {jobs.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title}
                  {job.company ? ` · ${job.company}` : ''}
                </option>
              ))}
            </select>
          </label>
          <div className="form-grid">
            <label className="form-field">
              Study hours per week
              <input
                type="number"
                required
                min="1"
                max="40"
                step="1"
                value={hours}
                disabled={!!busy}
                onChange={(event) => setHours(event.target.value)}
              />
            </label>
            <label className="form-field">
              Preferred duration in weeks
              <input
                type="number"
                min="1"
                max="52"
                step="1"
                value={weeks}
                disabled={!!busy}
                placeholder="Automatic"
                onChange={(event) => setWeeks(event.target.value)}
              />
            </label>
          </div>
          <p className="card-detail">
            Estimates use 30-minute sessions. The plan may take longer than requested to fit your
            weekly hours. Completed activities stay in your history.
          </p>
          <button className="primary-button" disabled={!!busy || !jobId}>
            {plan ? 'Regenerate roadmap' : 'Generate roadmap'}
          </button>
        </form>
      ) : (
        !busy &&
        !error && (
          <EmptyState title="No confirmed jobs">
            Save a target job and confirm its requirements in{' '}
            <Link to="/app/jobs">Job Matching</Link>.
          </EmptyState>
        )
      )}
      {plan && (
        <>
          <section className="card profile-section">
            <h2>{plan.job_title}</h2>
            {plan.stale && (
              <p className="match-warning" role="alert">
                This plan uses an outdated match. Regenerate to refresh the skill gaps and schedule.
              </p>
            )}
            {plan.progress.total > 0 && (
              <>
                <p role="status">
                  {plan.progress.completed} of {plan.progress.total} activities completed ·{' '}
                  {plan.progress.percent}%
                </p>
                <progress
                  aria-label="Completed learning activities"
                  value={plan.progress.completed}
                  max={plan.progress.total}
                />
              </>
            )}
            {!plan.gaps.length ? (
              <p>
                All requirements have matching evidence. Review your evidence or try a supported
                assessment.
              </p>
            ) : plan.estimated_weeks > 0 ? (
              <p>
                Estimated schedule · {plan.estimated_weeks}{' '}
                {plan.estimated_weeks === 1 ? 'week' : 'weeks'} at up to {plan.hours_per_week} hours
                per week
              </p>
            ) : (
              <p>
                All planned activities are complete. Review your skill evidence and reassess
                supported skills.
              </p>
            )}
            {plan.recommendations.length > 0 && (
              <div className="record-actions">
                {plan.recommendations.map((item) => (
                  <Link
                    key={item.skill_id}
                    className="secondary-button"
                    to={`/app/assessments?skill_id=${item.skill_id}&job_id=${jobId}`}
                  >
                    {item.reassessment ? 'Reassess' : 'Assess'} {item.name}
                    {focusSkills.includes(item.skill_id) && ' · Selected in simulator'}
                  </Link>
                ))}
              </div>
            )}
          </section>
          <TaskList plan={plan} busy={!!busy} update={update} focusSkills={focusSkills} />
        </>
      )}
    </>
  );
}
