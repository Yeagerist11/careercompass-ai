import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router';
import { BriefcaseBusiness, Edit3, Plus, Trash2 } from 'lucide-react';
import { EmptyState, ErrorState, LoadingState } from '../../components/Feedback';
import { errorMessage } from '../../services/auth';
import { fetchProfile, fetchRoles, fetchSkills } from '../profiles/api';
import type { Profile, Role, Skill } from '../profiles/api';
import {
  calculateMatch,
  confirmJob,
  extractJob,
  listJobs,
  listMatches,
  matchExplanation,
  rankJobs,
  removeJob,
  saveJob,
} from './api';
import type {
  ConfirmFields,
  Job,
  JobFields,
  Match,
  MatchMode,
  Priority,
  Ranking,
  Requirement,
} from './api';
import { MatchReport, matchModeLabel } from './MatchReport';

const blank: JobFields = {
  title: '',
  company: '',
  body: '',
  role_id: null,
  employment_type: 'unspecified',
  location: '',
  workplace: 'unspecified',
};
function JobForm({
  job,
  roles,
  busy,
  onSave,
  onCancel,
}: {
  job?: Job;
  roles: Role[];
  busy: boolean;
  onSave: (fields: JobFields, job?: Job, extract?: boolean) => Promise<void>;
  onCancel: () => void;
}) {
  const [fields, setFields] = useState<JobFields>(
    job
      ? {
          title: job.title,
          company: job.company,
          body: job.body,
          role_id: job.role_id,
          employment_type: job.employment_type,
          location: job.location,
          workplace: job.workplace,
        }
      : blank,
  );
  function update<K extends keyof JobFields>(key: K, value: JobFields[K]) {
    setFields((current) => ({ ...current, [key]: value }));
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void onSave(
      fields,
      job,
      !job ||
        job.body !== fields.body ||
        job.title !== fields.title ||
        job.role_id !== fields.role_id,
    );
  }
  return (
    <section className="card profile-section">
      <h2>{job ? 'Edit job description' : 'Add a job description'}</h2>
      <p className="card-detail">
        Paste the real job requirements. Review extracted skills before matching.
      </p>
      <form className="form-stack" onSubmit={submit}>
        <div className="form-grid">
          <label className="form-field">
            Job title
            <input
              value={fields.title}
              required
              maxLength={160}
              onChange={(e) => update('title', e.target.value)}
            />
          </label>
          <label className="form-field">
            Company
            <input
              value={fields.company}
              maxLength={160}
              onChange={(e) => update('company', e.target.value)}
            />
          </label>
          <label className="form-field">
            Career role
            <select
              value={fields.role_id || ''}
              onChange={(e) => update('role_id', e.target.value || null)}
            >
              <option value="">Unspecified</option>
              {roles.map((role) => (
                <option key={role.id} value={role.id}>
                  {role.title}
                </option>
              ))}
            </select>
          </label>
          <label className="form-field">
            Employment type
            <select
              value={fields.employment_type}
              onChange={(e) =>
                update('employment_type', e.target.value as JobFields['employment_type'])
              }
            >
              <option value="unspecified">Unspecified</option>
              <option value="full_time">Full-time</option>
              <option value="part_time">Part-time</option>
              <option value="contract">Contract</option>
              <option value="internship">Internship</option>
              <option value="other">Other</option>
            </select>
          </label>
          <label className="form-field">
            Location
            <input
              maxLength={160}
              value={fields.location}
              onChange={(e) => update('location', e.target.value)}
            />
          </label>
          <label className="form-field">
            Workplace preference
            <select
              value={fields.workplace}
              onChange={(e) => update('workplace', e.target.value as JobFields['workplace'])}
            >
              <option value="unspecified">Unspecified</option>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">On-site</option>
            </select>
          </label>
        </div>
        <label className="form-field">
          Job description
          <textarea
            required
            minLength={20}
            maxLength={20000}
            rows={9}
            value={fields.body}
            onChange={(e) => update('body', e.target.value)}
            placeholder="Paste the required qualifications, preferred qualifications and responsibilities…"
          />
        </label>
        <p className="field-hint">{fields.body.length.toLocaleString()} / 20,000 characters</p>
        <div className="form-actions">
          <button type="button" className="secondary-button" onClick={onCancel}>
            Cancel
          </button>
          <button type="submit" className="primary-button" disabled={busy}>
            {!job ||
            job.body !== fields.body ||
            job.title !== fields.title ||
            job.role_id !== fields.role_id
              ? 'Save and extract requirements'
              : 'Save job changes'}
          </button>
        </div>
      </form>
    </section>
  );
}

function ReviewRequirements({
  job,
  skills,
  busy,
  onConfirm,
  onExtract,
  onDirty,
}: {
  job: Job;
  skills: Skill[];
  busy: boolean;
  onConfirm: (fields: ConfirmFields) => Promise<void>;
  onExtract: () => Promise<void>;
  onDirty: () => void;
}) {
  const [requirements, setRequirements] = useState<Requirement[]>(job.requirements);
  const [minimum, setMinimum] = useState(job.min_experience_months?.toString() ?? '');
  const [context, setContext] = useState(job.experience_context);
  const [responsibilities, setResponsibilities] = useState(job.responsibilities);
  const [education, setEducation] = useState(job.education);
  const [certifications, setCertifications] = useState(job.certifications);
  const [add, setAdd] = useState('');
  const unresolved = requirements.some((item) => item.priority === 'unspecified');
  const [dirty, setDirty] = useState(false);
  const markDirty = () => {
    setDirty(true);
    onDirty();
  };
  const updatePriority = (id: string, priority: Priority) => {
    markDirty();
    setRequirements((current) =>
      current.map((item) => (item.skill_id === id ? { ...item, priority } : item)),
    );
  };
  return (
    <section className="card profile-section">
      <div className="resume-section-heading">
        <div>
          <h2>Review job requirements</h2>
          <p className="card-detail">
            {job.requirements_state === 'confirmed' && !dirty
              ? 'Requirements confirmed.'
              : 'Resolve uncertain priorities and confirm the requirements.'}
          </p>
        </div>
        <button className="secondary-button" disabled={busy} onClick={() => void onExtract()}>
          Re-extract requirements
        </button>
      </div>
      {!!job.extracted_title && <p>Detected job title: {job.extracted_title}</p>}
      {job.domain_keywords.length > 0 && (
        <div className="section-tags">
          {job.domain_keywords.map((word) => (
            <span className="evidence-badge" key={word}>
              {word.replaceAll('-', ' ')}
            </span>
          ))}
        </div>
      )}
      {job.extraction_warnings.length > 0 && (
        <div className="resume-warnings">
          <h3>Review notes</h3>
          <ul>
            {job.extraction_warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="record-list">
        {requirements.map((item) => (
          <article className="job-requirement-row" key={item.skill_id}>
            <div>
              <strong>{item.skill.name}</strong>
              <p>{item.source_excerpt}</p>
            </div>
            <label className="form-field">
              Priority
              <select
                aria-label={`Priority for ${item.skill.name}`}
                value={item.priority}
                disabled={busy}
                onChange={(e) => updatePriority(item.skill_id, e.target.value as Priority)}
              >
                <option value="required">Required</option>
                <option value="preferred">Preferred</option>
                <option value="unspecified">Needs review</option>
              </select>
            </label>
            <button
              className="icon-button"
              aria-label={`Remove requirement ${item.skill.name}`}
              disabled={busy}
              onClick={() => {
                markDirty();
                setRequirements((current) =>
                  current.filter((row) => row.skill_id !== item.skill_id),
                );
              }}
            >
              <Trash2 size={17} />
            </button>
          </article>
        ))}
      </div>
      {!requirements.length && (
        <p className="empty-inline">No requirements identified. Add the actual skills manually.</p>
      )}
      <div className="resume-add-skill">
        <label className="form-field">
          Add a requirement
          <select value={add} onChange={(e) => setAdd(e.target.value)}>
            <option value="">Choose a canonical skill</option>
            {skills
              .filter((skill) => !requirements.some((item) => item.skill_id === skill.id))
              .map((skill) => (
                <option key={skill.id} value={skill.id}>
                  {skill.name}
                </option>
              ))}
          </select>
        </label>
        <button
          className="secondary-button"
          disabled={!add || busy || requirements.length >= 100}
          onClick={() => {
            const skill = skills.find((item) => item.id === add);
            if (skill) {
              markDirty();
              setRequirements((current) => [
                ...current,
                {
                  id: skill.id,
                  skill,
                  skill_id: skill.id,
                  priority: 'unspecified',
                  confirmed: false,
                  source_excerpt: 'Added during review',
                },
              ]);
            }
            setAdd('');
          }}
        >
          Add requirement
        </button>
      </div>
      <form
        className="form-stack"
        onSubmit={(event) => {
          event.preventDefault();
          if (unresolved || !requirements.length) return;
          void onConfirm({
            requirements: requirements.map(({ skill_id, priority }) => ({
              skill_id,
              priority: priority as 'required' | 'preferred',
            })),
            min_experience_months: minimum === '' ? null : Number(minimum),
            experience_context: context,
            responsibilities,
            education,
            certifications,
          });
        }}
      >
        <div className="form-grid">
          <label className="form-field">
            Minimum relevant experience (months)
            <input
              type="number"
              min={0}
              max={600}
              step={1}
              value={minimum}
              onChange={(e) => {
                markDirty();
                setMinimum(e.target.value);
              }}
              placeholder="Not specified"
            />
          </label>
          <label className="form-field">
            Relevant experience context
            <input
              maxLength={4000}
              required={Number(minimum) > 0}
              value={context}
              onChange={(e) => {
                markDirty();
                setContext(e.target.value);
              }}
              placeholder="e.g. Backend Developer"
            />
          </label>
        </div>
        <label className="form-field">
          Responsibilities
          <textarea
            rows={4}
            maxLength={4000}
            value={responsibilities}
            onChange={(e) => {
              markDirty();
              setResponsibilities(e.target.value);
            }}
          />
        </label>
        <div className="form-grid">
          <label className="form-field">
            Educational requirements
            <textarea
              rows={3}
              maxLength={4000}
              value={education}
              onChange={(e) => {
                markDirty();
                setEducation(e.target.value);
              }}
            />
          </label>
          <label className="form-field">
            Certifications
            <textarea
              rows={3}
              maxLength={4000}
              value={certifications}
              onChange={(e) => {
                markDirty();
                setCertifications(e.target.value);
              }}
            />
          </label>
        </div>
        <p className="card-detail">
          Education, certifications and employment preferences are informational in this scoring
          version.
        </p>
        <div className="form-actions">
          <button
            className="primary-button"
            type="submit"
            disabled={
              busy ||
              unresolved ||
              !requirements.length ||
              (!dirty && job.requirements_state === 'confirmed')
            }
          >
            Confirm requirements
          </button>
        </div>
      </form>
    </section>
  );
}

export function JobPage() {
  const [params] = useSearchParams();
  const targetId = params.get('job_id');
  const [jobs, setJobs] = useState<Job[]>([]);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [roles, setRoles] = useState<Role[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [editor, setEditor] = useState<'new' | Job | null>(null);
  const [selected, setSelected] = useState<Job | null>(null);
  const [reviewDirty, setReviewDirty] = useState(false);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [mode, setMode] = useState<MatchMode>('auto');
  const [match, setMatch] = useState<Match | null>(null);
  const [history, setHistory] = useState<Match[]>([]);
  const [ranking, setRanking] = useState<Ranking | null>(null);
  const [chosen, setChosen] = useState<string[]>([]);
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState<'score' | 'title' | 'ascending'>('score');
  const reload = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [items, candidate, skillList, roleList] = await Promise.all([
        listJobs(),
        fetchProfile(),
        fetchSkills(),
        fetchRoles(),
      ]);
      setJobs(items);
      setProfile(candidate);
      setSkills(skillList);
      setRoles(roleList);
      if (!items.length) setEditor('new');
      const target = items.find((item) => item.id === targetId);
      if (target) {
        setSelected(target);
        const reports = await listMatches(target);
        setHistory(reports);
        setMatch(reports[0] || null);
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [targetId]);
  useEffect(() => {
    queueMicrotask(() => void reload());
  }, [reload]);
  async function action(label: string, operation: () => Promise<void>) {
    setBusy(label);
    setError('');
    setNotice('');
    try {
      await operation();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy('');
    }
  }
  function replace(job: Job) {
    setJobs((current) => [job, ...current.filter((item) => item.id !== job.id)]);
    setSelected(job);
    setReviewDirty(false);
    if (job.requirements_state !== 'confirmed')
      setChosen((current) => current.filter((id) => id !== job.id));
    setMatch(null);
    setRanking(null);
  }
  async function open(job: Job) {
    await action('Loading saved reports…', async () => {
      setSelected(job);
      setReviewDirty(false);
      setEditor(null);
      const reports = await listMatches(job);
      setHistory(reports);
      setMatch(reports[0] || null);
    });
  }
  async function store(fields: JobFields, existing?: Job, extract?: boolean) {
    await action('Saving job description…', async () => {
      const saved = await saveJob(fields, existing);
      replace(saved);
      setEditor(null);
      setHistory([]);
      if (extract) {
        setBusy('Extracting job requirements…');
        replace(await extractJob(saved));
      }
      setNotice('Job description saved. Review the requirements below.');
    });
  }
  async function extract() {
    if (!selected) return;
    await action('Extracting requirements…', async () => {
      replace(await extractJob(selected));
      setHistory(await listMatches(selected));
    });
  }
  async function confirm(fields: ConfirmFields) {
    if (!selected) return;
    await action('Confirming requirements…', async () => {
      const confirmed = await confirmJob(selected, fields);
      replace(confirmed);
      setHistory(await listMatches(confirmed));
      setNotice('Job requirements confirmed.');
    });
  }
  async function calculate() {
    if (!selected) return;
    await action('Calculating compatibility…', async () => {
      const result = await calculateMatch(selected, mode);
      setMatch(result);
      setHistory(await listMatches(selected));
      setNotice('Compatibility report ready.');
    });
  }
  const comparable = jobs.filter((job) => job.requirements_state === 'confirmed');
  const ranked =
    ranking?.results
      .filter((item) =>
        `${item.job_title} ${item.company}`.toLowerCase().includes(search.toLowerCase()),
      )
      .sort((a, b) =>
        sort === 'title'
          ? a.job_title.localeCompare(b.job_title)
          : sort === 'ascending'
            ? Number(a.score) - Number(b.score) || a.job_title.localeCompare(b.job_title)
            : Number(b.score) - Number(a.score) || a.job_title.localeCompare(b.job_title),
      ) || [];
  const profileReviewed = !!profile?.profile_confirmed_at;
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Job Matching</h1>
          <p>Compare reviewed job requirements with your recorded career evidence.</p>
        </div>
        <button
          className="primary-button"
          disabled={!!busy}
          onClick={() => {
            setEditor('new');
            setSelected(null);
            setMatch(null);
          }}
        >
          {' '}
          <Plus size={18} /> Add job
        </button>
      </header>
      {loading ? (
        <LoadingState label="Loading job workspace…" />
      ) : (
        <>
          {error && <ErrorState message={error} retry={() => void reload()} />}
          {notice && (
            <p className="success-message" role="status">
              {notice}
            </p>
          )}
          {busy && <LoadingState label={busy} />}
          <section className="card profile-section">
            <div className="section-heading">
              <div>
                <h2>Candidate profile</h2>
                <p className="card-detail">
                  {profileReviewed
                    ? 'Reviewed profile ready for matching.'
                    : 'Review and confirm your candidate profile to calculate compatibility.'}
                </p>
              </div>
              <Link className="secondary-button" to="/app/profile">
                {profileReviewed ? 'My Profile' : 'Review profile'}
              </Link>
            </div>
          </section>
          {editor && (
            <JobForm
              key={editor === 'new' ? 'new' : `${editor.id}-${editor.revision}`}
              job={editor === 'new' ? undefined : editor}
              roles={roles}
              busy={!!busy}
              onCancel={() => setEditor(null)}
              onSave={store}
            />
          )}
          <section className="card profile-section">
            <h2>Saved jobs</h2>
            {!jobs.length ? (
              <EmptyState title="No jobs saved">
                Add your first job description to begin.
              </EmptyState>
            ) : (
              <div className="record-list">
                {jobs.map((job) => (
                  <article className="record-row" key={job.id}>
                    <div>
                      <h3>
                        <BriefcaseBusiness size={16} /> {job.title}
                      </h3>
                      <p>
                        {job.company || 'Company unspecified'} ·{' '}
                        {job.requirements_state === 'confirmed'
                          ? 'Confirmed requirements'
                          : 'Draft requirements'}{' '}
                        · {job.requirements.length} skills
                      </p>
                    </div>
                    <div className="record-actions">
                      <button
                        className="secondary-button"
                        disabled={!!busy}
                        onClick={() => void open(job)}
                      >
                        View
                      </button>
                      <button
                        className="icon-button"
                        aria-label={`Edit ${job.title}`}
                        disabled={!!busy}
                        onClick={() => setEditor(job)}
                      >
                        <Edit3 size={17} />
                      </button>
                      <button
                        className="icon-button"
                        aria-label={`Delete ${job.title}`}
                        disabled={!!busy}
                        onClick={() => setDeleting(job.id)}
                      >
                        <Trash2 size={17} />
                      </button>
                    </div>
                    {deleting === job.id && (
                      <div className="inline-confirm">
                        <span>Delete this job and its match reports?</span>
                        <button className="secondary-button" onClick={() => setDeleting(null)}>
                          Cancel
                        </button>
                        <button
                          className="danger-button"
                          disabled={!!busy}
                          onClick={() =>
                            void action('Deleting job…', async () => {
                              await removeJob(job);
                              setJobs((current) => current.filter((item) => item.id !== job.id));
                              setChosen((current) => current.filter((id) => id !== job.id));
                              setDeleting(null);
                              setRanking(null);
                              if (selected?.id === job.id) {
                                setSelected(null);
                                setMatch(null);
                              }
                            })
                          }
                        >
                          Confirm delete
                        </button>
                      </div>
                    )}
                  </article>
                ))}
              </div>
            )}
          </section>
          {selected && (
            <>
              <div className="resume-section-heading resume-document">
                <div>
                  <h2>{selected.title}</h2>
                  <p>{selected.company || 'Company unspecified'}</p>
                </div>
                <span className="evidence-badge">Revision {selected.revision}</span>
              </div>
              <details className="card job-description-preview">
                <summary>Original job description</summary>
                <p>{selected.body}</p>
              </details>
              <ReviewRequirements
                key={`${selected.id}-${selected.revision}`}
                job={selected}
                skills={skills}
                busy={!!busy}
                onConfirm={confirm}
                onExtract={extract}
                onDirty={() => {
                  setReviewDirty(true);
                  setMatch(null);
                  setRanking(null);
                }}
              />
              <section className="card profile-section">
                <h2>Calculate compatibility</h2>
                <label className="form-field">
                  Scoring method
                  <select value={mode} onChange={(e) => setMode(e.target.value as MatchMode)}>
                    <option value="auto">Auto (hybrid when available)</option>
                    <option value="baseline">Rule-based baseline</option>
                  </select>
                </label>
                <button
                  className="primary-button"
                  disabled={
                    !!busy ||
                    !profileReviewed ||
                    reviewDirty ||
                    selected.requirements_state !== 'confirmed'
                  }
                  onClick={() => void calculate()}
                >
                  Calculate compatibility
                </button>
                {history.length > 0 && (
                  <label className="form-field">
                    Saved compatibility reports
                    <select
                      value={match?.id || ''}
                      onChange={(e) =>
                        void action('Loading report…', async () =>
                          setMatch(await matchExplanation(e.target.value)),
                        )
                      }
                    >
                      <option value="" disabled>
                        Choose report
                      </option>
                      {history.map((item) => (
                        <option key={item.id} value={item.id}>
                          {Number(item.score).toFixed(2)} · {matchModeLabel(item.mode)}
                          {item.stale ? ' · outdated' : ''}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
              </section>
              {match && (
                <>
                  <MatchReport match={match} />
                  {!match.stale && (
                    <Link className="primary-button" to={`/app/gaps?job_id=${match.job_id}`}>
                      Review skill gaps
                    </Link>
                  )}
                </>
              )}
            </>
          )}
          <section className="card profile-section">
            <h2>Rank saved jobs</h2>
            <p className="card-detail">
              Compare up to ten confirmed jobs against the same reviewed profile and scoring method.
            </p>
            {comparable.length === 0 ? (
              <p className="empty-inline">Confirm requirements for saved jobs to compare them.</p>
            ) : (
              <fieldset>
                <legend>Select jobs to compare</legend>
                <div className="choice-grid">
                  {comparable.map((job) => (
                    <label className="choice" key={job.id}>
                      <input
                        type="checkbox"
                        disabled={!!busy || (chosen.length >= 10 && !chosen.includes(job.id))}
                        checked={chosen.includes(job.id)}
                        onChange={() =>
                          setChosen((current) =>
                            current.includes(job.id)
                              ? current.filter((id) => id !== job.id)
                              : [...current, job.id],
                          )
                        }
                      />
                      {job.title}
                    </label>
                  ))}
                </div>
              </fieldset>
            )}
            <label className="form-field">
              Ranking method
              <select value={mode} onChange={(e) => setMode(e.target.value as MatchMode)}>
                <option value="auto">Auto (hybrid when all jobs support it)</option>
                <option value="baseline">Rule-based baseline</option>
              </select>
            </label>
            <button
              className="primary-button"
              disabled={
                !!busy ||
                !profileReviewed ||
                !chosen.length ||
                (reviewDirty && !!selected && chosen.includes(selected.id))
              }
              onClick={() =>
                void action('Ranking jobs…', async () => {
                  setRanking(await rankJobs(chosen, mode));
                  setNotice('Job ranking ready.');
                })
              }
            >
              Rank selected jobs
            </button>
            {ranking && (
              <>
                <div className="resume-section-heading">
                  <h3>Ranked jobs</h3>
                  <span className="evidence-badge">{matchModeLabel(ranking.mode)}</span>
                </div>
                {ranking.limitations.map((item) => (
                  <p className="match-warning" key={item}>
                    {item}
                  </p>
                ))}
                <div className="form-grid">
                  <label className="form-field">
                    Filter results
                    <input
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      placeholder="Job title or company"
                    />
                  </label>
                  <label className="form-field">
                    Sort results
                    <select value={sort} onChange={(e) => setSort(e.target.value as typeof sort)}>
                      <option value="score">Compatibility high to low</option>
                      <option value="ascending">Compatibility low to high</option>
                      <option value="title">Job title</option>
                    </select>
                  </label>
                </div>
                <div className="record-list">
                  {ranked.map((item, index) => (
                    <article className="rank-row" key={item.id}>
                      <div>
                        <small>#{index + 1}</small>
                        <h3>{item.job_title}</h3>
                        <p>{item.company || 'Company unspecified'}</p>
                        <p>
                          {
                            item.gaps.filter(
                              (gap) => gap.priority === 'required' && gap.status === 'matched',
                            ).length
                          }{' '}
                          / {item.gaps.filter((gap) => gap.priority === 'required').length} required
                          matched
                        </p>
                        <p>
                          Missing:{' '}
                          {item.gaps
                            .filter(
                              (gap) => gap.priority === 'required' && gap.status !== 'matched',
                            )
                            .map((gap) => gap.name)
                            .join(', ') || 'No missing required skills'}
                        </p>
                        <p>
                          Experience:{' '}
                          {item.experience.known_months === null
                            ? 'Unknown'
                            : `${item.experience.known_months} months recorded`}
                        </p>
                      </div>
                      <div className="rank-score">
                        <strong>{Number(item.score).toFixed(2)}</strong>
                        <p>out of 100</p>
                        <button
                          className="secondary-button"
                          onClick={() =>
                            void action('Loading compatibility report…', async () => {
                              setSelected(jobs.find((job) => job.id === item.job_id) || null);
                              setMatch(await matchExplanation(item.id));
                              setHistory([]);
                              document
                                .getElementById('match-heading')
                                ?.scrollIntoView({ behavior: 'smooth' });
                            })
                          }
                        >
                          Open report
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              </>
            )}
          </section>
        </>
      )}
    </>
  );
}
