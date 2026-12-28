import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { LoadingState, EmptyState, ErrorState } from '../../components/Feedback';
import { api } from '../../services/api';
import { errorMessage } from '../../services/auth';
import { calculateMatch, listJobs, listMatches } from './api';
import type { Gap, Job, Match } from './api';

interface GapRow extends Gap {
  improvement_points: number;
}
interface CommonGap {
  skill_id: string;
  name: string;
  status: Gap['status'];
  required_jobs: number;
  preferred_jobs: number;
  jobs: { id: string; title: string; priority: string }[];
}
interface Preview {
  before: number;
  after: number;
  delta: number;
  mode: string;
}
const label = (status: Gap['status']) =>
  status === 'partial' ? 'Unverified' : status === 'matched' ? 'Matched' : 'Missing';

export function GapPage() {
  const [params] = useSearchParams();
  const targetId = params.get('job_id');
  const [jobs, setJobs] = useState<Job[]>([]);
  const [common, setCommon] = useState<{ jobs: number; results: CommonGap[] }>({
    jobs: 0,
    results: [],
  });
  const [jobId, setJobId] = useState('');
  const [match, setMatch] = useState<Match | null>(null);
  const [rows, setRows] = useState<GapRow[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [filter, setFilter] = useState<'all' | 'required' | 'preferred'>('all');
  const [busy, setBusy] = useState('Loading saved jobs…');
  const [error, setError] = useState('');
  const run = useCallback(async (message: string, action: () => Promise<void>) => {
    setBusy(message);
    setError('');
    try {
      await action();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy('');
    }
  }, []);
  const display = useCallback(async (result: Match) => {
    const response = await api.get<{ results: GapRow[]; stale: boolean }>(
      `matches/${result.id}/gaps/`,
    );
    setMatch({ ...result, stale: response.data.stale });
    setRows(response.data.results);
  }, []);
  const loadReports = useCallback(
    async (job: Job) => {
      const history = await listMatches(job);
      if (history[0]) await display(history[0]);
    },
    [display],
  );
  const load = useCallback(async () => {
    await run('Loading saved jobs…', async () => {
      const [items, aggregate] = await Promise.all([
        listJobs(),
        api.get<typeof common>('matches/gaps/common/'),
      ]);
      setJobs(items.filter((item) => item.requirements_state === 'confirmed'));
      setCommon(aggregate.data);
      setMatch(null);
      setRows([]);
      setJobId('');
      setSelected([]);
      setPreview(null);
      const target = items.find(
        (job) => job.id === targetId && job.requirements_state === 'confirmed',
      );
      if (target) {
        setJobId(target.id);
        await loadReports(target);
      }
    });
  }, [run, targetId, loadReports]);
  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load]);
  async function choose(id: string) {
    setJobId(id);
    setMatch(null);
    setRows([]);
    setSelected([]);
    setPreview(null);
    const job = jobs.find((item) => item.id === id);
    if (job)
      await run('Loading skill gaps…', async () => {
        await loadReports(job);
      });
  }
  async function refresh() {
    const job = jobs.find((item) => item.id === jobId);
    if (job)
      await run('Calculating current match…', async () => {
        setSelected([]);
        setPreview(null);
        await display(await calculateMatch(job, 'auto'));
      });
  }
  async function estimate() {
    if (match)
      await run('Calculating hypothetical improvement…', async () => {
        setPreview(
          (await api.post<Preview>(`matches/${match.id}/gaps/preview/`, { skill_ids: selected }))
            .data,
        );
      });
  }
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Skill-Gap Analysis</h1>
          <p>
            Review required and preferred skills, then explore the effect of adding reported
            evidence.
          </p>
        </div>
        <Link
          className="secondary-button"
          to={jobId ? `/app/assessments?job_id=${jobId}` : '/app/assessments'}
        >
          Continue to Assessments
        </Link>
      </header>
      {error && <ErrorState message={error} retry={() => void load()} />}
      {busy && <LoadingState label={busy} />}
      <section className="card profile-section">
        <h2>Target job</h2>
        {jobs.length ? (
          <>
            <label className="form-field">
              Saved confirmed job
              <select value={jobId} disabled={!!busy} onChange={(e) => void choose(e.target.value)}>
                <option value="">Select a job</option>
                {jobs.map((job) => (
                  <option value={job.id} key={job.id}>
                    {job.title}
                    {job.company ? ` · ${job.company}` : ''}
                  </option>
                ))}
              </select>
            </label>
            {jobId && (
              <button className="primary-button" disabled={!!busy} onClick={() => void refresh()}>
                {match ? 'Recalculate current match' : 'Calculate skill gaps'}
              </button>
            )}
          </>
        ) : (
          <EmptyState title="No confirmed jobs">
            Add and confirm job requirements in Job Matching.
          </EmptyState>
        )}
      </section>
      {match && (
        <>
          <section className="card profile-section">
            <h2>{match.job_title}</h2>
            <p>
              {Number(match.score).toFixed(2)} / 100 ·{' '}
              {match.mode === 'semantic' ? 'Hybrid semantic' : 'Rule-based baseline'}
            </p>
            {match.stale && (
              <p className="match-warning">
                Outdated report. Recalculate before previewing improvement.
              </p>
            )}
            <div className="match-score-summary">
              {(['matched', 'missing', 'partial'] as const).map((status) => (
                <div key={status}>
                  <strong>{rows.filter((row) => row.status === status).length}</strong>
                  <p>{label(status)}</p>
                </div>
              ))}
            </div>
            <p className="card-detail">
              Matched skills can include reported claims or assessment evidence. Unverified means
              evidence below confirmed strength, including partial assessment results.
            </p>
            <label className="form-field">
              Requirement filter
              <select value={filter} onChange={(e) => setFilter(e.target.value as typeof filter)}>
                <option value="all">All requirements</option>
                <option value="required">Required</option>
                <option value="preferred">Preferred</option>
              </select>
            </label>
            <div className="record-list">
              {rows
                .filter((row) => filter === 'all' || row.priority === filter)
                .map((row) => (
                  <article className="record-row" key={row.skill_id}>
                    <div>
                      <h3>{row.name}</h3>
                      <p>
                        {row.priority} · {label(row.status)} · Evidence strength{' '}
                        {row.strength.toFixed(2)}
                      </p>
                      <p>
                        {row.evidence_types.length
                          ? row.evidence_types.map((type) => type.replaceAll('_', ' ')).join(', ')
                          : 'No recorded evidence'}
                      </p>
                      {row.status !== 'matched' && (
                        <p>
                          Potential gain: {row.improvement_points.toFixed(2)} points if confirmed at
                          0.75 strength.
                        </p>
                      )}
                    </div>
                    {row.status !== 'matched' && (
                      <label className="choice">
                        <input
                          type="checkbox"
                          disabled={
                            !!busy ||
                            match.stale ||
                            (selected.length >= 20 && !selected.includes(row.skill_id))
                          }
                          checked={selected.includes(row.skill_id)}
                          onChange={() => {
                            setSelected((current) =>
                              current.includes(row.skill_id)
                                ? current.filter((id) => id !== row.skill_id)
                                : [...current, row.skill_id],
                            );
                            setPreview(null);
                          }}
                        />
                        Include {row.name}
                      </label>
                    )}
                  </article>
                ))}
            </div>
            <p className="card-detail">
              Priority order: required gaps first, then preferred; lower strength first within each
              group.
            </p>
          </section>
          <section className="card profile-section">
            <h2>Hypothetical improvement</h2>
            <p>
              Assume selected skills reach confirmed reported strength (0.75). Semantic and
              experience factors remain fixed. Your profile and saved scores are unchanged.
            </p>
            <button
              className="primary-button"
              disabled={!!busy || match.stale || !selected.length}
              onClick={() => void estimate()}
            >
              Preview score improvement
            </button>
            {preview && (
              <div className="match-score-summary" role="status">
                <div>
                  <strong>{preview.before.toFixed(2)}</strong>
                  <p>Current score</p>
                </div>
                <div>
                  <strong>{preview.after.toFixed(2)}</strong>
                  <p>Hypothetical score</p>
                </div>
                <div>
                  <strong>+{preview.delta.toFixed(2)}</strong>
                  <p>Potential points</p>
                </div>
              </div>
            )}
          </section>
        </>
      )}
      <section className="card profile-section">
        <h2>Common skill gaps across saved jobs</h2>
        <p className="card-detail">
          Current profile evidence compared with {common.jobs} confirmed jobs. Required occurrences
          take priority.
        </p>
        {common.results.length ? (
          <div className="record-list">
            {common.results.map((row) => (
              <article className="record-row" key={row.skill_id}>
                <div>
                  <h3>{row.name}</h3>
                  <p>
                    {label(row.status)} · Required in {row.required_jobs} · Preferred in{' '}
                    {row.preferred_jobs}
                  </p>
                  <p>{row.jobs.map((item) => item.title).join(', ')}</p>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <p className="empty-inline">No outstanding gaps found in confirmed jobs.</p>
        )}
      </section>
    </>
  );
}
