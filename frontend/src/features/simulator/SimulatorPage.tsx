import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { EmptyState, ErrorState, LoadingState } from '../../components/Feedback';
import { api } from '../../services/api';
import { errorMessage } from '../../services/auth';
import { listJobs } from '../jobs/api';
import type { Factor, Gap, Job, MatchMode, ActualMode } from '../jobs/api';
import { factorLabels, matchModeLabel } from '../jobs/MatchReport';

interface Score {
  score: number;
  factors: Factor[];
  gaps: Gap[];
  limitations: string[];
}
interface Comparison {
  job_id: string;
  job_title: string;
  job_revision: number;
  profile_revision: number;
  before: Score;
  after: Score;
  delta: number;
  hypothetical_skills: string[];
}
interface Scenario {
  results: Comparison[];
  mode: ActualMode;
  assessment_skill_ids: string[];
  limitations: string[];
}
type Selection = Record<string, 'reported' | 'demonstrated'>;

function ScoreCard({ row, simulated }: { row: Comparison; simulated: boolean }) {
  const remaining = (simulated ? row.after : row.before).gaps.filter(
    (gap) => gap.status !== 'matched',
  );
  const params = new URLSearchParams({ job_id: row.job_id });
  for (const skill of row.hypothetical_skills) params.append('skill_id', skill);
  return (
    <section className="card profile-section match-report">
      <h2>{row.job_title}</h2>
      <div className="match-score-summary">
        <div>
          <strong>{row.before.score.toFixed(2)}</strong>
          <p>Current compatibility / 100</p>
          <progress
            aria-label={`Current compatibility for ${row.job_title}`}
            max={100}
            value={row.before.score}
          />
        </div>
        {simulated && (
          <>
            <div>
              <strong>{row.after.score.toFixed(2)}</strong>
              <p>Simulated compatibility / 100</p>
              <progress
                aria-label={`Simulated compatibility for ${row.job_title}`}
                max={100}
                value={row.after.score}
              />
            </div>
            <div>
              <strong>+{row.delta.toFixed(2)}</strong>
              <p>Potential points</p>
            </div>
          </>
        )}
      </div>
      {simulated && !row.hypothetical_skills.length && <p>No selected skills apply to this job.</p>}
      <h3>Factor contributions</h3>
      <div className="factor-list">
        {row.before.factors.map((factor) => {
          const after = row.after.factors.find((item) => item.key === factor.key);
          const fixed = factor.key === 'experience' || factor.key === 'semantic';
          return (
            <article className="factor-row" key={factor.key}>
              <div>
                <h3>{factorLabels[factor.key]}</h3>
                <p>{fixed ? 'Fixed in this scenario' : 'Recalculated from skill evidence'}</p>
              </div>
              <div>
                <strong>{(factor.active_weight * 100).toFixed(1)}%</strong>
                <p>Active weight</p>
              </div>
              <div>
                <strong>{factor.value === null ? 'N/A' : factor.contribution.toFixed(2)}</strong>
                <p>Current points</p>
              </div>
              {simulated && after && (
                <div>
                  <strong>{after.value === null ? 'N/A' : after.contribution.toFixed(2)}</strong>
                  <p>Simulated points</p>
                </div>
              )}
            </article>
          );
        })}
      </div>
      <h3>{simulated ? 'Remaining skill gaps' : 'Current skill gaps'}</h3>
      {remaining.length ? (
        <div className="match-skill-list">
          {remaining.map((gap) => (
            <div className="match-skill-row" key={gap.skill_id}>
              <strong>{gap.name}</strong>
              <span>{gap.priority}</span>
              <span className={`match-status ${gap.status}`}>
                {gap.status === 'partial' ? 'Unverified' : 'Missing'}
              </span>
            </div>
          ))}
        </div>
      ) : (
        <p>All job requirements have matching evidence in this view.</p>
      )}
      {simulated && row.hypothetical_skills.length > 0 && (
        <Link className="secondary-button" to={`/app/roadmap?${params}`}>
          Explore selected skills in roadmap
        </Link>
      )}
    </section>
  );
}

export function SimulatorPage() {
  const [params] = useSearchParams();
  const targetId = params.get('job_id');
  const [jobs, setJobs] = useState<Job[]>([]);
  const [target, setTarget] = useState('');
  const [others, setOthers] = useState<string[]>([]);
  const [mode, setMode] = useState<MatchMode>('auto');
  const [current, setCurrent] = useState<Scenario | null>(null);
  const [simulation, setSimulation] = useState<Scenario | null>(null);
  const [selection, setSelection] = useState<Selection>({});
  const [busy, setBusy] = useState('Loading saved jobs…');
  const [error, setError] = useState('');

  const run = useCallback(async (label: string, action: () => Promise<void>) => {
    setBusy(label);
    setError('');
    try {
      await action();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy('');
    }
  }, []);

  const load = useCallback(
    () =>
      run('Loading saved jobs…', async () => {
        const items = (await listJobs()).filter((job) => job.requirements_state === 'confirmed');
        setJobs(items);
        const target = items.find((job) => job.id === targetId);
        if (target) {
          setTarget(target.id);
          const { data } = await api.post<Scenario>(
            'simulator/',
            { job_ids: [target.id], mode: 'auto', hypothetical_skill_ids: [] },
            { timeout: 90000 },
          );
          setCurrent(data);
        }
      }),
    [run, targetId],
  );

  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load]);

  function clearScenario() {
    setSelection({});
    setSimulation(null);
  }

  function loadScores(ids: string[], requested: MatchMode) {
    clearScenario();
    setCurrent(null);
    setError('');
    if (!ids[0]) return;
    void run('Calculating current compatibility…', async () => {
      const { data } = await api.post<Scenario>(
        'simulator/',
        { job_ids: ids, mode: requested, hypothetical_skill_ids: [] },
        { timeout: 90000 },
      );
      setCurrent(data);
    });
  }

  function simulate() {
    if (!current) return;
    void run('Recalculating combined improvements…', async () => {
      const { data } = await api.post<Scenario>(
        'simulator/',
        {
          job_ids: [target, ...others],
          mode,
          hypothetical_skill_ids: Object.keys(selection),
          demonstrated_skill_ids: Object.keys(selection).filter(
            (id) => selection[id] === 'demonstrated',
          ),
          profile_revision: current.results[0]?.profile_revision,
          job_revisions: Object.fromEntries(
            current.results.map((row) => [row.job_id, row.job_revision]),
          ),
        },
        { timeout: 90000 },
      );
      setSimulation(data);
      setCurrent(data);
    });
  }

  const scores = simulation ?? current;
  const skills = new Map<string, Gap>();
  for (const result of current?.results ?? []) {
    for (const gap of result.before.gaps) {
      if (gap.status !== 'matched' || current?.assessment_skill_ids.includes(gap.skill_id))
        skills.set(gap.skill_id, gap);
    }
  }
  const selectedCount = Object.keys(selection).length;
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Career Simulator</h1>
          <p>
            Explore hypothetical skill improvements. Compatibility measures job alignment and is
            never a hiring probability.
          </p>
        </div>
        <Link to={target ? `/app/gaps?job_id=${target}` : '/app/gaps'} className="secondary-button">
          Review skill gaps
        </Link>
      </header>
      {busy && <LoadingState label={busy} />}
      {error && (
        <ErrorState
          message={error}
          retry={() => (target ? loadScores([target, ...others], mode) : void load())}
        />
      )}
      {jobs.length ? (
        <section className="card profile-section form-stack">
          <div className="form-grid">
            <label className="form-field">
              Target job
              <select
                value={target}
                disabled={!!busy}
                onChange={(event) => {
                  const id = event.target.value;
                  setTarget(id);
                  setOthers([]);
                  loadScores([id], mode);
                }}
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
            <label className="form-field">
              Scoring mode
              <select
                value={mode}
                disabled={!!busy}
                onChange={(event) => {
                  const requested = event.target.value as MatchMode;
                  setMode(requested);
                  loadScores([target, ...others], requested);
                }}
              >
                <option value="auto">Automatic</option>
                <option value="baseline">Rule-based baseline</option>
              </select>
            </label>
          </div>
          {target && jobs.length > 1 && (
            <fieldset disabled={!!busy}>
              <legend>Compare up to four additional jobs</legend>
              <div className="choice-grid">
                {jobs
                  .filter((job) => job.id !== target)
                  .map((job) => (
                    <label key={job.id} className="choice">
                      <input
                        type="checkbox"
                        checked={others.includes(job.id)}
                        disabled={others.length === 4 && !others.includes(job.id)}
                        onChange={(event) => {
                          const ids = event.target.checked
                            ? [...others, job.id]
                            : others.filter((id) => id !== job.id);
                          setOthers(ids);
                          loadScores([target, ...ids], mode);
                        }}
                      />
                      {job.title}
                      {job.company ? ` · ${job.company}` : ''}
                    </label>
                  ))}
              </div>
            </fieldset>
          )}
        </section>
      ) : (
        !busy &&
        !error && (
          <EmptyState title="No confirmed jobs">
            Save a job and confirm its requirements in <Link to="/app/jobs">Job Matching</Link>.
          </EmptyState>
        )
      )}
      {current && (
        <section className="card profile-section">
          <h2>Hypothetical skill evidence</h2>
          <p className="card-detail">
            Reported evidence assumes strength 0.75. A hypothetical assessment pass assumes 1.00 for
            supported skills. Semantic similarity and experience stay fixed. Your profile and
            assessment results are untouched.
          </p>
          <p>{matchModeLabel(current.mode)}</p>
          {current.limitations.map((text) => (
            <p key={text} className="match-warning">
              {text}
            </p>
          ))}
          {skills.size ? (
            <>
              <div className="record-list">
                {Array.from(skills.values()).map((gap) => (
                  <div className="record-row" key={gap.skill_id}>
                    <div>
                      <h3>{gap.name}</h3>
                      <p>
                        {gap.status === 'missing'
                          ? 'Missing'
                          : gap.status === 'partial'
                            ? 'Partial evidence'
                            : 'Reported evidence'}{' '}
                        · Current strength {gap.strength.toFixed(2)}
                      </p>
                    </div>
                    <label className="form-field">
                      Assumed evidence
                      <select
                        aria-label={`Assumed evidence for ${gap.name}`}
                        value={selection[gap.skill_id] ?? ''}
                        disabled={!!busy || (selectedCount >= 20 && !selection[gap.skill_id])}
                        onChange={(event) => {
                          const next = { ...selection };
                          if (event.target.value)
                            next[gap.skill_id] = event.target.value as Selection[string];
                          else delete next[gap.skill_id];
                          setSelection(next);
                          setSimulation(null);
                        }}
                      >
                        <option value="">Keep current</option>
                        {gap.status !== 'matched' && (
                          <option value="reported">Reported · 0.75</option>
                        )}
                        {current.assessment_skill_ids.includes(gap.skill_id) && (
                          <option value="demonstrated">Assessment pass · 1.00</option>
                        )}
                      </select>
                    </label>
                  </div>
                ))}
              </div>
              <div className="record-actions">
                <button
                  className="primary-button"
                  disabled={!!busy || !selectedCount}
                  onClick={simulate}
                >
                  Simulate improvements
                </button>
                <button
                  className="secondary-button"
                  disabled={!!busy || !selectedCount}
                  onClick={clearScenario}
                >
                  Clear scenario
                </button>
                <span>{selectedCount} of 20 skills selected</span>
              </div>
            </>
          ) : (
            <p>No eligible skill improvements for these jobs.</p>
          )}
        </section>
      )}
      {scores && (
        <div aria-live="polite" className="profile-sections">
          {scores.results.map((row) => (
            <ScoreCard key={row.job_id} row={row} simulated={!!simulation} />
          ))}
        </div>
      )}
    </>
  );
}
