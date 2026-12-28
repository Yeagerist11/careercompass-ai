import { useState } from 'react';
import type { FormEvent } from 'react';
import { Edit3, Plus, Trash2 } from 'lucide-react';
import { updateUserName, useAuth } from '../../services/auth';
import { removeRecord, saveProfile, saveRecord, saveSkill } from './api';
import type { FormValue, Profile, ProfileRecord, Proficiency, RecordKind, Role } from './api';
import type { ProfileData } from './useProfileData';

export function PersonalForm({ data, onSaved }: { data: ProfileData; onSaved?: () => void }) {
  const { user } = useAuth();
  const { profile, busy, mutate } = data;
  const [name, setName] = useState(user?.display_name || '');
  const [headline, setHeadline] = useState(profile?.headline || '');
  const [summary, setSummary] = useState(profile?.summary || '');
  const [location, setLocation] = useState(profile?.location_preference || '');
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) return;
    if (
      await mutate(async () => {
        await saveProfile(profile, { headline, summary, location_preference: location });
        if (name.trim() !== user?.display_name) await updateUserName(name.trim());
      })
    )
      onSaved?.();
  }
  return (
    <section className="card profile-section">
      <h2>Personal and professional information</h2>
      <form className="form-stack" onSubmit={submit}>
        <div className="form-grid">
          <label className="form-field">
            Full name
            <input
              required
              maxLength={120}
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoComplete="name"
            />
          </label>
          <label className="form-field">
            Email address
            <input value={user?.email || ''} readOnly type="email" />
          </label>
          <label className="form-field">
            Professional headline
            <input
              maxLength={160}
              value={headline}
              onChange={(e) => setHeadline(e.target.value)}
              placeholder="e.g. Data science student"
            />
          </label>
          <label className="form-field">
            Location preference
            <input
              maxLength={120}
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="City or preferred region"
            />
          </label>
        </div>
        <label className="form-field">
          Professional summary
          <textarea
            rows={4}
            maxLength={4000}
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            placeholder="Describe your interests, strengths, and experience in your own words."
          />
        </label>
        <div className="form-actions">
          <button type="submit" disabled={busy} className="primary-button">
            {busy ? 'Saving…' : onSaved ? 'Save and continue' : 'Save personal information'}
          </button>
        </div>
      </form>
    </section>
  );
}

export function GoalsForm({ data, onSaved }: { data: ProfileData; onSaved?: () => void }) {
  const { profile, roles, busy, mutate } = data;
  const [primary, setPrimary] = useState(profile?.primary_role_id || '');
  const [targets, setTargets] = useState(profile?.target_role_ids || []);
  const [preference, setPreference] = useState<Profile['employment_preference']>(
    profile?.employment_preference || 'unspecified',
  );
  const [hours, setHours] = useState(profile?.available_hours_per_week?.toString() || '');
  function selectPrimary(id: string) {
    setPrimary(id);
    if (id) setTargets((items) => Array.from(new Set([...items, id])));
  }
  function toggle(role: Role) {
    setTargets((items) =>
      items.includes(role.id) ? items.filter((id) => id !== role.id) : [...items, role.id],
    );
  }
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (
      await mutate(() =>
        saveProfile(profile, {
          primary_role_id: primary || null,
          target_role_ids: targets,
          employment_preference: preference,
          available_hours_per_week: hours ? Number(hours) : null,
        }),
      )
    )
      onSaved?.();
  }
  return (
    <section className="card profile-section">
      <h2>Career preferences</h2>
      <form className="form-stack" onSubmit={submit}>
        <div className="form-grid">
          <label className="form-field">
            Primary target role
            <select value={primary} onChange={(e) => selectPrimary(e.target.value)}>
              <option value="">Choose a target role</option>
              {roles.map((role) => (
                <option key={role.id} value={role.id}>
                  {role.title}
                </option>
              ))}
            </select>
          </label>
          <label className="form-field">
            Work preference
            <select
              value={preference}
              onChange={(e) => setPreference(e.target.value as Profile['employment_preference'])}
            >
              <option value="unspecified">Unspecified</option>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">On-site</option>
            </select>
          </label>
          <label className="form-field">
            Learning hours per week (optional)
            <input
              type="number"
              min={1}
              max={40}
              value={hours}
              onChange={(e) => setHours(e.target.value)}
            />
          </label>
        </div>
        <fieldset>
          <legend>Additional target roles (optional)</legend>
          <div className="choice-grid">
            {roles
              .filter((role) => role.id !== primary)
              .map((role) => (
                <label className="choice" key={role.id}>
                  <input
                    type="checkbox"
                    checked={targets.includes(role.id)}
                    disabled={targets.length >= 10 && !targets.includes(role.id)}
                    onChange={() => toggle(role)}
                  />
                  {role.title}
                </label>
              ))}
          </div>
        </fieldset>
        <div className="form-actions">
          <button type="submit" className="primary-button" disabled={busy}>
            {busy ? 'Saving…' : onSaved ? 'Save goals and continue' : 'Save career preferences'}
          </button>
        </div>
      </form>
    </section>
  );
}

interface Field {
  key: string;
  label: string;
  type?: 'date' | 'url' | 'textarea' | 'checkbox';
  required?: boolean;
  maxLength?: number;
}
export const recordConfig: Record<
  RecordKind,
  { title: string; singular: string; primary: string; secondary: string; fields: Field[] }
> = {
  education: {
    title: 'Education',
    singular: 'education',
    primary: 'qualification',
    secondary: 'institution',
    fields: [
      { key: 'institution', label: 'Institution', required: true, maxLength: 200 },
      { key: 'qualification', label: 'Qualification', required: true, maxLength: 160 },
      { key: 'field', label: 'Field of study', maxLength: 120 },
      { key: 'start_date', label: 'Start date', type: 'date' },
      { key: 'end_date', label: 'End date', type: 'date' },
    ],
  },
  experience: {
    title: 'Work and internship experience',
    singular: 'experience',
    primary: 'title',
    secondary: 'organization',
    fields: [
      { key: 'organization', label: 'Organization', required: true, maxLength: 200 },
      { key: 'title', label: 'Role or job title', required: true, maxLength: 160 },
      { key: 'description', label: 'Description', type: 'textarea', maxLength: 4000 },
      { key: 'start_date', label: 'Start date', type: 'date' },
      { key: 'end_date', label: 'End date', type: 'date' },
      { key: 'is_current', label: 'Current role', type: 'checkbox' },
    ],
  },
  projects: {
    title: 'Projects',
    singular: 'project',
    primary: 'title',
    secondary: 'description',
    fields: [
      { key: 'title', label: 'Project title', required: true, maxLength: 160 },
      { key: 'description', label: 'Description', type: 'textarea', maxLength: 4000 },
      { key: 'url', label: 'Project URL (optional)', type: 'url' },
      { key: 'start_date', label: 'Start date', type: 'date' },
      { key: 'end_date', label: 'End date', type: 'date' },
    ],
  },
  certifications: {
    title: 'Certifications',
    singular: 'certification',
    primary: 'name',
    secondary: 'issuer',
    fields: [
      { key: 'name', label: 'Certification name', required: true, maxLength: 160 },
      { key: 'issuer', label: 'Issuer', maxLength: 160 },
      { key: 'issued_on', label: 'Issue date', type: 'date' },
      { key: 'expires_on', label: 'Expiry date', type: 'date' },
      { key: 'credential_url', label: 'Credential URL (optional)', type: 'url' },
    ],
  },
};

function recordValue(record: ProfileRecord | undefined, key: string): FormValue {
  return record ? ((record as unknown as Record<string, FormValue>)[key] ?? '') : '';
}

export function RecordSection({ kind, data }: { kind: RecordKind; data: ProfileData }) {
  const { profile, busy, mutate } = data;
  const config = recordConfig[kind];
  const rows = profile?.[kind] || [];
  const [draft, setDraft] = useState<{ id?: string; values: Record<string, FormValue> } | null>(
    null,
  );
  const [removing, setRemoving] = useState<string | null>(null);
  function edit(record?: ProfileRecord) {
    setDraft({
      id: record?.id,
      values: Object.fromEntries(
        config.fields.map((field) => [
          field.key,
          field.type === 'checkbox'
            ? !!recordValue(record, field.key)
            : recordValue(record, field.key),
        ]),
      ),
    });
    setRemoving(null);
  }
  function update(field: string, value: FormValue) {
    setDraft((previous) =>
      previous
        ? {
            ...previous,
            values: {
              ...previous.values,
              [field]: value,
              ...(field === 'is_current' && value ? { end_date: '' } : {}),
            },
          }
        : previous,
    );
  }
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!profile || !draft) return;
    const body = Object.fromEntries(
      config.fields.map((field) => [
        field.key,
        field.type === 'checkbox'
          ? !!draft.values[field.key]
          : field.type === 'date' || field.type === 'url'
            ? draft.values[field.key] || null
            : String(draft.values[field.key] || '').trim(),
      ]),
    );
    if (await mutate(() => saveRecord(profile, kind, body, draft.id))) setDraft(null);
  }
  async function remove(id: string) {
    if (profile && (await mutate(() => removeRecord(profile, kind, id)))) setRemoving(null);
  }
  return (
    <section className="card profile-section">
      <div className="section-heading">
        <h2>{config.title}</h2>
        <button className="secondary-button" disabled={!profile || busy} onClick={() => edit()}>
          <Plus size={17} /> Add {config.singular}
        </button>
      </div>
      {rows.length === 0 && !draft && (
        <p className="empty-inline">
          No {config.title.toLowerCase()} recorded. Add an entry if applicable.
        </p>
      )}
      <div className="record-list">
        {rows.map((record) => (
          <article className="record-row" key={record.id}>
            <div>
              <h3>{String(recordValue(record, config.primary))}</h3>
              <p>{String(recordValue(record, config.secondary))}</p>
              {recordValue(record, 'source_resume_id') && (
                <span className="evidence-badge">Resume import</span>
              )}
              <p className="field-hint">
                {[
                  String(
                    recordValue(record, 'start_date') || recordValue(record, 'issued_on') || '',
                  ),
                  String(
                    recordValue(record, 'end_date') ||
                      recordValue(record, 'expires_on') ||
                      (recordValue(record, 'is_current') ? 'Present' : ''),
                  ),
                ]
                  .filter(Boolean)
                  .join(' – ')}
              </p>
            </div>
            <div className="record-actions">
              <button
                type="button"
                className="icon-button"
                aria-label={`Edit ${config.singular} ${recordValue(record, config.primary)}`}
                onClick={() => edit(record)}
                disabled={busy}
              >
                <Edit3 size={17} />
              </button>
              <button
                type="button"
                className="icon-button"
                aria-label={`Remove ${config.singular} ${recordValue(record, config.primary)}`}
                onClick={() => setRemoving(record.id)}
                disabled={busy}
              >
                <Trash2 size={17} />
              </button>
            </div>
            {removing === record.id && (
              <div className="inline-confirm">
                <span>Remove this entry?</span>
                <button className="secondary-button" onClick={() => setRemoving(null)}>
                  Cancel
                </button>
                <button
                  className="danger-button"
                  disabled={busy}
                  onClick={() => void remove(record.id)}
                >
                  Confirm remove
                </button>
              </div>
            )}
          </article>
        ))}
      </div>
      {draft && (
        <form className="form-stack record-form" onSubmit={submit}>
          <h3>
            {draft.id ? 'Edit' : 'Add'} {config.singular}
          </h3>
          <div className="form-grid">
            {config.fields.map((field) => (
              <label
                className={`form-field ${field.type === 'textarea' ? 'span-two' : ''}`}
                key={field.key}
              >
                {field.type !== 'checkbox' && field.label}
                {field.type === 'checkbox' ? (
                  <span className="choice">
                    <input
                      type="checkbox"
                      checked={!!draft.values[field.key]}
                      onChange={(e) => update(field.key, e.target.checked)}
                    />
                    {field.label}
                  </span>
                ) : field.type === 'textarea' ? (
                  <textarea
                    rows={3}
                    maxLength={field.maxLength}
                    required={field.required}
                    value={String(draft.values[field.key] || '')}
                    onChange={(e) => update(field.key, e.target.value)}
                  />
                ) : (
                  <input
                    type={field.type || 'text'}
                    required={field.required}
                    maxLength={field.maxLength}
                    disabled={field.key === 'end_date' && !!draft.values.is_current}
                    value={String(draft.values[field.key] || '')}
                    onChange={(e) => update(field.key, e.target.value)}
                  />
                )}
              </label>
            ))}
          </div>
          <div className="form-actions">
            <button
              type="button"
              className="secondary-button"
              disabled={busy}
              onClick={() => setDraft(null)}
            >
              Cancel
            </button>
            <button type="submit" className="primary-button" disabled={busy}>
              {busy ? 'Saving…' : `Save ${config.singular}`}
            </button>
          </div>
        </form>
      )}
    </section>
  );
}

export function ExperienceKnown({ data }: { data: ProfileData }) {
  return (
    <section className="card profile-section">
      <label className="choice">
        <input
          type="checkbox"
          disabled={data.busy || !data.profile}
          checked={!!data.profile?.experience_known}
          onChange={(event) => {
            const value = event.target.checked;
            void data.mutate(() => saveProfile(data.profile, { experience_known: value }));
          }}
        />{' '}
        I have reviewed my work experience, including if I have none to record.
      </label>
    </section>
  );
}

export function SkillsSection({ data }: { data: ProfileData }) {
  const { profile, skills, busy, mutate } = data;
  const [selected, setSelected] = useState('');
  const [proficiency, setProficiency] = useState<Proficiency>('unspecified');
  const [note, setNote] = useState('');
  const [editId, setEditId] = useState<string | null>(null);
  const [removing, setRemoving] = useState<string | null>(null);
  const reported =
    profile?.skills.filter((item) =>
      item.evidence.some((entry) => entry.source_type === 'manual'),
    ) || [];
  const demonstrated =
    profile?.skills.filter((item) =>
      item.evidence.some((entry) => entry.source_type === 'assessment'),
    ) || [];
  const resumeReported =
    profile?.skills.filter((item) =>
      item.evidence.some((entry) => entry.source_type === 'resume'),
    ) || [];
  function reset() {
    setSelected('');
    setProficiency('unspecified');
    setNote('');
    setEditId(null);
  }
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!profile || !selected) return;
    if (
      await mutate(() =>
        saveSkill(profile, { skill_id: selected, proficiency, note }, editId || undefined),
      )
    )
      reset();
  }
  return (
    <section className="card profile-section">
      <h2>Technical and professional skills</h2>
      <p className="card-detail">
        Your skill claims are self-reported. Assessment results appear separately below.
      </p>
      <form className="form-stack skill-form" onSubmit={submit}>
        <div className="form-grid">
          <label className="form-field">
            Skill
            <select
              required
              value={selected}
              disabled={!!editId}
              onChange={(e) => setSelected(e.target.value)}
            >
              <option value="">Choose a skill</option>
              {skills
                .filter(
                  (item) =>
                    item.id === selected || !reported.some((row) => row.skill.id === item.id),
                )
                .map((skill) => (
                  <option key={skill.id} value={skill.id}>
                    {skill.name}
                  </option>
                ))}
            </select>
          </label>
          <label className="form-field">
            Self-reported proficiency
            <select
              value={proficiency}
              onChange={(e) => setProficiency(e.target.value as Proficiency)}
            >
              <option value="unspecified">Unspecified</option>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>
        </div>
        <label className="form-field">
          Notes (optional)
          <textarea
            rows={2}
            maxLength={500}
            value={note}
            onChange={(e) => setNote(e.target.value)}
          />
        </label>
        <div className="form-actions">
          {editId && (
            <button type="button" className="secondary-button" onClick={reset}>
              Cancel edit
            </button>
          )}
          <button className="primary-button" disabled={busy || !profile} type="submit">
            {busy ? 'Saving…' : editId ? 'Save skill' : 'Add skill'}
          </button>
        </div>
      </form>
      <h3>Self-reported skills ({reported.length})</h3>
      {!reported.length && <p className="empty-inline">No self-reported skills yet.</p>}
      <div className="record-list">
        {reported.flatMap((item) =>
          item.evidence
            .filter((e) => e.source_type === 'manual')
            .map((entry) => (
              <article className="record-row" key={entry.id}>
                <div>
                  <h3>{item.skill.name}</h3>
                  <p>
                    <span className="evidence-badge">Self-reported</span> {entry.proficiency}
                  </p>
                  {entry.note && <p>{entry.note}</p>}
                </div>
                <div className="record-actions">
                  <button
                    className="icon-button"
                    aria-label={`Edit skill ${item.skill.name}`}
                    disabled={busy}
                    onClick={() => {
                      setSelected(item.skill.id);
                      setEditId(entry.id);
                      setProficiency(entry.proficiency);
                      setNote(entry.note);
                    }}
                  >
                    <Edit3 size={17} />
                  </button>
                  <button
                    className="icon-button"
                    aria-label={`Remove skill ${item.skill.name}`}
                    disabled={busy}
                    onClick={() => setRemoving(entry.id)}
                  >
                    <Trash2 size={17} />
                  </button>
                </div>
                {removing === entry.id && (
                  <div className="inline-confirm">
                    <span>Remove this skill?</span>
                    <button className="secondary-button" onClick={() => setRemoving(null)}>
                      Cancel
                    </button>
                    <button
                      className="danger-button"
                      disabled={busy}
                      onClick={async () => {
                        if (
                          profile &&
                          (await mutate(() => removeRecord(profile, 'skills', entry.id)))
                        ) {
                          setRemoving(null);
                          reset();
                        }
                      }}
                    >
                      Confirm remove
                    </button>
                  </div>
                )}
              </article>
            )),
        )}
      </div>
      <div className="demonstrated-section">
        <h3>Resume-reported skills ({resumeReported.length})</h3>
        {resumeReported.length ? (
          resumeReported.flatMap((item) =>
            item.evidence
              .filter((entry) => entry.source_type === 'resume')
              .map((entry) => (
                <article className="record-row" key={entry.id}>
                  <div>
                    <h3>{item.skill.name}</h3>
                    <p>
                      <span className="evidence-badge">Resume-reported</span>{' '}
                      {entry.confirmation_state === 'confirmed'
                        ? 'Candidate reviewed'
                        : 'Unconfirmed'}
                    </p>
                    {entry.note && <p>{entry.note}</p>}
                  </div>
                </article>
              )),
          )
        ) : (
          <p className="empty-inline">No resume-reported skills yet.</p>
        )}
        <h3>Demonstrated skills ({demonstrated.length})</h3>
        {demonstrated.length ? (
          demonstrated.map((item) => (
            <p key={item.skill.id}>
              {item.skill.name} · Best assessment score {item.assessment_score}% ·{' '}
              {item.strength === 1 ? 'Passed' : 'Partial knowledge'}
            </p>
          ))
        ) : (
          <p className="empty-inline">
            Complete a skill assessment to record evidence of your knowledge.
          </p>
        )}
      </div>
    </section>
  );
}
