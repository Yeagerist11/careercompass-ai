import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, FileText, UploadCloud, AlertCircle, RefreshCw, Trash2 } from 'lucide-react';
import { Link, useSearchParams } from 'react-router';
import { EmptyState, ErrorState, LoadingState } from '../../components/Feedback';
import { errorMessage } from '../../services/auth';
import { fetchProfile, fetchSkills } from '../profiles/api';
import type { FormValue, RecordKind, Skill } from '../profiles/api';
import { recordConfig } from '../profiles/ProfileForms';
import {
  confirmResume,
  correctResume,
  deleteResume,
  extractResume,
  getAnalysis,
  listResumes,
  resumeLimits,
  uploadResume,
  statusLabel,
} from './api';
import type { Analysis, Corrections, Draft, DraftRecords, Resume } from './api';

const kinds: RecordKind[] = ['education', 'experience', 'projects', 'certifications'];

function Review({
  analysis,
  catalog,
  busy,
  onSave,
  onConfirm,
}: {
  analysis: Analysis & { draft: Draft };
  catalog: Skill[];
  busy: boolean;
  onSave: (payload: Corrections) => Promise<void>;
  onConfirm: (payload: Corrections, includeSummary: boolean) => Promise<void>;
}) {
  const [draft, setDraft] = useState(analysis.draft);
  const [excluded, setExcluded] = useState<string[]>([]);
  const [summary, setSummary] = useState(false);
  const [newSkill, setNewSkill] = useState('');
  const [review, setReview] = useState(false);
  function toggle(key: string) {
    setExcluded((current) =>
      current.includes(key) ? current.filter((item) => item !== key) : [...current, key],
    );
  }
  function update(kind: RecordKind, index: number, field: string, value: FormValue) {
    setDraft((current) => ({
      ...current,
      [kind]: current[kind].map((entry, position) =>
        position === index ? { ...entry, [field]: value } : entry,
      ),
    }));
  }
  function payload(): Corrections {
    const records = Object.fromEntries(
      kinds.map((kind) => [
        kind,
        draft[kind].filter((_, index) => !excluded.includes(`${kind}-${index}`)),
      ]),
    ) as DraftRecords;
    const { name, email, phone } = draft.personal;
    return {
      analysis_revision: analysis.resume.analysis_revision,
      personal: { name, email, phone },
      summary: draft.summary,
      ...records,
      skills: draft.skills
        .filter((skill) => !excluded.includes(skill.skill_id))
        .map(({ skill_id }) => ({ skill_id })),
    };
  }
  const selected = payload();
  return (
    <div className="resume-review">
      <section className="card profile-section" aria-labelledby="quality-heading">
        <div className="resume-section-heading">
          <div>
            <h2 id="quality-heading">Analysis overview</h2>
            <p className="card-detail">Document completeness checks for your review.</p>
          </div>
          <span className="evidence-badge">{draft.methodology}</span>
        </div>
        <div className="resume-quality-summary">
          <strong>
            {draft.quality.filter((item) => item.passed).length} of {draft.quality.length}
          </strong>
          <span>document checks met</span>
          <progress
            max={draft.quality.length}
            value={draft.quality.filter((item) => item.passed).length}
            aria-label="Document checks met"
          />
        </div>
        <div className="quality-grid">
          {draft.quality.map((check) => (
            <div key={check.key} className="quality-item">
              {check.passed ? (
                <CheckCircle2 size={17} className="quality-met" />
              ) : (
                <AlertCircle size={17} className="quality-review" />
              )}
              <span>{check.label}</span>
              <small>{check.passed ? 'Present' : 'Review'}</small>
            </div>
          ))}
        </div>
        <h3>Detected sections</h3>
        <div className="section-tags">
          {Object.entries(draft.sections).map(([key, count]) => (
            <span className="evidence-badge" key={key}>
              {key} · {count} lines
            </span>
          ))}
        </div>
        {draft.warnings.length > 0 && (
          <div className="resume-warnings">
            <h3>Extraction warnings</h3>
            <ul>
              {draft.warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </div>
        )}
      </section>
      <section className="card profile-section">
        <h2>Extracted skills & evidence</h2>
        <p className="card-detail">
          Resume-reported claims. Review the selected skills and correct omissions.
        </p>
        {!draft.skills.length && (
          <p className="empty-inline">
            No catalog skills detected. Add any relevant skill supported by your resume.
          </p>
        )}
        <div className="resume-skill-grid">
          {draft.skills.map((skill) => (
            <article className="resume-skill" key={skill.skill_id}>
              <label className="choice">
                <input
                  type="checkbox"
                  checked={!excluded.includes(skill.skill_id)}
                  onChange={() => toggle(skill.skill_id)}
                  disabled={busy}
                />
                <strong>{skill.name}</strong>
              </label>
              <div className="section-tags">
                <span className="evidence-badge">{skill.category}</span>
                <small>{skill.confidence_label.replaceAll('_', ' ')}</small>
              </div>
              <p>{skill.source_excerpt}</p>
            </article>
          ))}
        </div>
        <div className="resume-add-skill">
          <label className="form-field">
            Add a missing skill
            <select value={newSkill} onChange={(e) => setNewSkill(e.target.value)}>
              <option value="">Choose catalog skill</option>
              {catalog
                .filter((skill) => !draft.skills.some((item) => item.skill_id === skill.id))
                .map((skill) => (
                  <option key={skill.id} value={skill.id}>
                    {skill.name}
                  </option>
                ))}
            </select>
          </label>
          <button
            className="secondary-button"
            disabled={!newSkill || busy}
            onClick={() => {
              const skill = catalog.find((item) => item.id === newSkill);
              if (skill)
                setDraft((current) => ({
                  ...current,
                  skills: [
                    ...current.skills,
                    {
                      skill_id: skill.id,
                      name: skill.name,
                      category: skill.category,
                      source_excerpt: 'Added during candidate review',
                      confidence_label: 'user_corrected',
                    },
                  ],
                }));
              setNewSkill('');
            }}
          >
            Add skill
          </button>
        </div>
      </section>
      <section className="card profile-section">
        <h2>Candidate information</h2>
        <p className="card-detail">
          Correct extracted details. Contact details stay within this resume review.
        </p>
        <div className="form-grid">
          {(['name', 'email', 'phone'] as const).map((key) => (
            <label className="form-field" key={key}>
              {key === 'name'
                ? 'Candidate name'
                : key === 'email'
                  ? 'Extracted email'
                  : 'Phone number'}
              <input
                value={draft.personal[key]}
                type={key === 'email' ? 'email' : 'text'}
                maxLength={key === 'phone' ? 40 : key === 'email' ? 254 : 160}
                onChange={(event) =>
                  setDraft((current) => ({
                    ...current,
                    personal: { ...current.personal, [key]: event.target.value },
                  }))
                }
              />
            </label>
          ))}
        </div>
        <label className="form-field">
          Extracted professional summary
          <textarea
            rows={4}
            maxLength={4000}
            value={draft.summary}
            onChange={(event) =>
              setDraft((current) => ({ ...current, summary: event.target.value }))
            }
          />
        </label>
        <label className="choice">
          <input
            type="checkbox"
            checked={summary}
            onChange={(event) => setSummary(event.target.checked)}
          />
          Import summary if your profile has no independent summary
        </label>
        {kinds.map((kind) => (
          <div className="review-records" key={kind}>
            <div className="section-heading">
              <h3>{recordConfig[kind].title}</h3>
              <button
                type="button"
                className="secondary-button"
                disabled={busy || draft[kind].length >= 30}
                onClick={() =>
                  setDraft((current) => ({
                    ...current,
                    [kind]: [
                      ...current[kind],
                      Object.fromEntries(
                        recordConfig[kind].fields.map((field) => [
                          field.key,
                          field.type === 'checkbox'
                            ? false
                            : field.type === 'date' || field.type === 'url'
                              ? null
                              : '',
                        ]),
                      ),
                    ],
                  }))
                }
              >
                Add missing {recordConfig[kind].singular}
              </button>
            </div>
            {!draft[kind].length && <p className="empty-inline">No entries detected.</p>}
            {draft[kind].map((entry, index) => (
              <fieldset className="record-form" key={`${kind}-${index}`}>
                <legend>
                  <label className="choice">
                    <input
                      type="checkbox"
                      checked={!excluded.includes(`${kind}-${index}`)}
                      onChange={() => toggle(`${kind}-${index}`)}
                    />
                    Include {recordConfig[kind].singular} {index + 1}
                  </label>
                </legend>
                <div className="form-grid">
                  {recordConfig[kind].fields.map((field) => (
                    <label
                      className={`form-field ${field.type === 'textarea' ? 'span-two' : ''}`}
                      key={field.key}
                    >
                      {field.label}
                      {field.type === 'textarea' ? (
                        <textarea
                          rows={3}
                          maxLength={field.maxLength}
                          value={String(entry[field.key] ?? '')}
                          onChange={(e) => update(kind, index, field.key, e.target.value)}
                        />
                      ) : field.type === 'checkbox' ? (
                        <input
                          type="checkbox"
                          checked={!!entry[field.key]}
                          onChange={(e) => update(kind, index, field.key, e.target.checked)}
                        />
                      ) : (
                        <input
                          type={field.type || 'text'}
                          maxLength={field.maxLength}
                          value={String(entry[field.key] ?? '')}
                          onChange={(e) =>
                            update(
                              kind,
                              index,
                              field.key,
                              e.target.value ||
                                (['date', 'url'].includes(field.type || '') ? null : ''),
                            )
                          }
                        />
                      )}
                    </label>
                  ))}
                </div>
              </fieldset>
            ))}
          </div>
        ))}
      </section>
      <section className="card profile-section">
        <h2>Improvement recommendations</h2>
        {draft.suggestions.length ? (
          <ol className="resume-recommendations">
            {draft.suggestions.map((suggestion) => (
              <li key={suggestion}>{suggestion}</li>
            ))}
          </ol>
        ) : (
          <p>All current document checks are met. Review the extracted information for accuracy.</p>
        )}
      </section>
      <section className="card profile-section">
        <h2>Review and import</h2>
        <p className="card-detail">
          Selected information is stored with resume provenance. Existing independent entries and
          skills are preserved.
        </p>
        <div className="section-tags">
          <span className="evidence-badge">{selected.skills.length} skills</span>
          {kinds.map((kind) => (
            <span className="evidence-badge" key={kind}>
              {selected[kind].length} {recordConfig[kind].title.toLowerCase()}
            </span>
          ))}
        </div>
        <div className="form-actions">
          <button
            className="secondary-button"
            disabled={busy}
            onClick={() => void onSave(payload())}
          >
            Save corrections
          </button>
          <button className="primary-button" disabled={busy} onClick={() => setReview(true)}>
            Review selected import
          </button>
        </div>
        {review && (
          <div className="resume-confirm">
            <h3>Confirm selected information?</h3>
            <p>
              Import the selected records and skills after saving corrections. Reimporting this
              resume replaces its own prior imported records.
            </p>
            <div className="form-actions">
              <button className="secondary-button" onClick={() => setReview(false)}>
                Cancel
              </button>
              <button
                className="primary-button"
                disabled={busy}
                onClick={() => void onConfirm(payload(), summary)}
              >
                Confirm profile import
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

export function ResumePage() {
  const [params] = useSearchParams();
  const resumeId = params.get('resume_id');
  const [history, setHistory] = useState<Resume[]>([]);
  const [catalog, setCatalog] = useState<Skill[]>([]);
  const [maxBytes, setMaxBytes] = useState(0);
  const [loading, setLoading] = useState(true);
  const [file, setFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState('');
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [drag, setDrag] = useState(false);
  const [deleting, setDeleting] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [items, limits, skills] = await Promise.all([
        listResumes(),
        resumeLimits(),
        fetchSkills(),
      ]);
      setHistory(items);
      setMaxBytes(limits.max_bytes);
      setCatalog(skills);
      if (resumeId && items.some((item) => item.id === resumeId))
        setAnalysis(await getAnalysis(resumeId));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [resumeId]);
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
  function selectFile(value?: File) {
    setNotice('');
    setError('');
    setFile(null);
    if (!value) return;
    if (!/\.(pdf|docx)$/i.test(value.name)) {
      setError('Select a PDF or DOCX document.');
      return;
    }
    if (!value.size || value.size > maxBytes) {
      setError(`Choose a nonempty document up to ${(maxBytes / 1024 / 1024).toFixed(2)} MiB.`);
      return;
    }
    setFile(value);
  }
  async function process(id: string) {
    setBusy('Analyzing document…');
    try {
      setAnalysis(await extractResume(id));
      setNotice('Analysis ready. Review the extracted information below.');
    } catch (err) {
      setAnalysis(await getAnalysis(id));
      throw err;
    } finally {
      setHistory(await listResumes());
    }
  }
  async function upload() {
    if (!file) return;
    await action('Uploading document…', async () => {
      setProgress(0);
      const item = await uploadResume(file, setProgress);
      setFile(null);
      setAnalysis({ resume: item, draft: null });
      await process(item.id);
    });
  }
  async function open(item: Resume) {
    await action('Loading analysis…', async () => {
      setAnalysis(await getAnalysis(item.id));
    });
  }
  async function save(payload: Corrections) {
    if (!analysis) return;
    await action('Saving corrections…', async () => {
      setAnalysis(await correctResume(analysis.resume.id, payload));
      setHistory(await listResumes());
      setNotice('Corrections saved.');
    });
  }
  async function confirm(payload: Corrections, summary: boolean) {
    if (!analysis) return;
    await action('Importing selected information…', async () => {
      const current = await correctResume(analysis.resume.id, payload);
      setAnalysis(current);
      const profile = await fetchProfile();
      if (!profile) throw new Error('Profile unavailable');
      const result = await confirmResume(current.resume.id, profile, {
        analysis_revision: current.resume.analysis_revision,
        education: payload.education,
        experience: payload.experience,
        projects: payload.projects,
        certifications: payload.certifications,
        skills: payload.skills.map(({ skill_id }) => ({
          skill_id,
          include: true,
          confirmation_state: 'confirmed',
        })),
        include_summary: summary,
      });
      setAnalysis({ ...current, resume: result.resume });
      setHistory(await listResumes());
      setNotice(
        `Profile import confirmed. ${result.duplicates_skipped ? `${result.duplicates_skipped} existing entries retained.` : 'Selected information saved.'}`,
      );
    });
  }
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Resume Analyzer</h1>
          <p>Extract useful information, review evidence and build your candidate profile.</p>
        </div>
        <Link className="secondary-button" to="/app/jobs">
          Continue to Job Matching
        </Link>
      </header>
      {loading ? (
        <LoadingState label="Loading resume workspace…" />
      ) : (
        <>
          {error && (
            <div role="alert" className="error-state">
              <AlertCircle size={18} />
              <p>{error}</p>
              {!maxBytes && (
                <button className="secondary-button" onClick={() => void reload()}>
                  Retry
                </button>
              )}
            </div>
          )}
          {notice && (
            <p className="success-message" role="status">
              {notice}
            </p>
          )}
          {busy && <LoadingState label={busy} />}
          <section className="card profile-section">
            <h2>Upload your resume</h2>
            <p className="card-detail">
              PDF or DOCX · up to{' '}
              {maxBytes ? `${(maxBytes / 1024 / 1024).toFixed(2)} MiB` : 'configured limit'} ·
              private local analysis
            </p>
            <div
              className={`resume-drop ${drag ? 'resume-drag' : ''}`}
              onDragOver={(e) => {
                e.preventDefault();
                setDrag(true);
              }}
              onDragLeave={() => setDrag(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDrag(false);
                if (!busy && maxBytes) selectFile(e.dataTransfer.files[0]);
              }}
            >
              <UploadCloud size={34} aria-hidden="true" />
              <strong>{file ? file.name : 'Drag and drop your resume'}</strong>
              <span>
                {file
                  ? `${Math.ceil(file.size / 1024)} KiB selected`
                  : 'Or choose a file from your device'}
              </span>
              <label className="resume-file-label">
                Choose file
                <input
                  aria-label="Choose resume file"
                  type="file"
                  accept=".pdf,.docx"
                  disabled={!!busy || !maxBytes}
                  onChange={(e) => {
                    selectFile(e.target.files?.[0]);
                    e.target.value = '';
                  }}
                />
              </label>
            </div>
            {busy === 'Uploading document…' && (
              <progress value={progress} max={100} aria-label="Upload progress" />
            )}
            <div className="form-actions">
              <button
                className="primary-button"
                disabled={!file || !!busy}
                onClick={() => void upload()}
              >
                Upload and analyze
              </button>
            </div>
            <p className="card-detail">
              Scanned PDFs need selectable text. You can enter information manually in My Profile.
            </p>
          </section>
          <section className="card profile-section resume-history">
            <h2>Resume history</h2>
            {!history.length ? (
              <EmptyState title="No resumes yet">
                Upload a document to start your analysis.
              </EmptyState>
            ) : (
              <div className="record-list">
                {history.map((item) => (
                  <article className="record-row" key={item.id}>
                    <div>
                      <h3>
                        <FileText size={16} aria-hidden="true" /> {item.original_name}
                      </h3>
                      <p>
                        {statusLabel(item.status)} · {Math.ceil(item.size_bytes / 1024)} KiB ·{' '}
                        {new Date(item.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="record-actions">
                      <button
                        className="secondary-button"
                        disabled={!!busy || item.status === 'deleting'}
                        onClick={() => void open(item)}
                      >
                        View
                      </button>
                      <button
                        className="icon-button"
                        title="Reprocess"
                        aria-label={`Reprocess ${item.original_name}`}
                        disabled={!!busy || ['deleting', 'extracting'].includes(item.status)}
                        onClick={() => void action('Analyzing document…', () => process(item.id))}
                      >
                        <RefreshCw size={17} />
                      </button>
                      <button
                        className="icon-button"
                        title="Delete"
                        aria-label={`Delete ${item.original_name}`}
                        disabled={!!busy || item.status === 'extracting'}
                        onClick={() => setDeleting(item.id)}
                      >
                        <Trash2 size={17} />
                      </button>
                    </div>
                    {deleting === item.id && (
                      <div className="inline-confirm">
                        <span>Delete this file and its imported information?</span>
                        <button className="secondary-button" onClick={() => setDeleting(null)}>
                          Cancel
                        </button>
                        <button
                          className="danger-button"
                          disabled={!!busy}
                          onClick={() =>
                            void action('Deleting resume…', async () => {
                              const status = await deleteResume(item.id);
                              if (analysis?.resume.id === item.id) setAnalysis(null);
                              setHistory(await listResumes());
                              setDeleting(null);
                              setNotice(
                                status === 202
                                  ? 'Resume access removed. Private file cleanup is pending; retry deletion.'
                                  : 'Resume and its imported information deleted.',
                              );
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
          {analysis && (
            <>
              <div className="resume-section-heading resume-document">
                <div>
                  <h2>{analysis.resume.original_name}</h2>
                  <p>{statusLabel(analysis.resume.status)}</p>
                </div>
                {analysis.resume.status === 'confirmed' && (
                  <Link className="primary-button" to="/app/profile">
                    View saved profile
                  </Link>
                )}
              </div>
              {analysis.draft && ['draft', 'confirmed'].includes(analysis.resume.status) ? (
                <Review
                  key={`${analysis.resume.id}-${analysis.resume.analysis_revision}-${analysis.resume.status}`}
                  analysis={{ ...analysis, draft: analysis.draft }}
                  catalog={catalog}
                  busy={!!busy}
                  onSave={save}
                  onConfirm={confirm}
                />
              ) : (
                <section className="card profile-section">
                  <h2>Document status</h2>
                  {analysis.resume.warnings.map((warning) => (
                    <p key={warning}>{warning}</p>
                  ))}
                  {analysis.resume.status !== 'extracting' && (
                    <button
                      className="secondary-button"
                      disabled={!!busy}
                      onClick={() =>
                        void action('Analyzing document…', () => process(analysis.resume.id))
                      }
                    >
                      Analyze again
                    </button>
                  )}
                  {analysis.resume.status === 'extracting' && (
                    <button className="secondary-button" onClick={() => void open(analysis.resume)}>
                      Refresh status
                    </button>
                  )}
                </section>
              )}
            </>
          )}
        </>
      )}
      {!loading && !maxBytes && !error && (
        <ErrorState message="Upload configuration unavailable." retry={() => void reload()} />
      )}
    </>
  );
}
