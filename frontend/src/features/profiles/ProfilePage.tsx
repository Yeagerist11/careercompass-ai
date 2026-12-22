import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { CheckCircle2 } from 'lucide-react';
import { ErrorState, LoadingState } from '../../components/Feedback';
import { useAuth } from '../../services/auth';
import { completion, confirmProfile } from './api';
import {
  ExperienceKnown,
  GoalsForm,
  PersonalForm,
  RecordSection,
  SkillsSection,
} from './ProfileForms';
import { useProfileData } from './useProfileData';
import type { ProfileData } from './useProfileData';

function Progress({ data }: { data: ProfileData }) {
  const progress = completion(data.profile);
  return (
    <section className="card profile-progress">
      <div className="section-heading">
        <h2>Profile completion</h2>
        <strong>{progress.percent}%</strong>
      </div>
      <progress max={100} value={progress.percent} aria-label="Profile completion" />
      <p className="card-detail">
        {progress.completed} of 5 milestones saved. Optional information can be skipped.
      </p>
      <div className="milestone-list">
        {progress.milestones.map((item) => (
          <span key={item.label} className={item.done ? 'completed-milestone' : ''}>
            {item.done ? <CheckCircle2 size={16} /> : <span className="milestone-dot" />}
            {item.label}
          </span>
        ))}
      </div>
    </section>
  );
}

function ProfileReview({ data }: { data: ProfileData }) {
  const { profile, mutate, busy } = data;
  const hasEvidence = !!(
    profile?.skills.length ||
    profile?.projects.length ||
    profile?.experience.length
  );
  return (
    <section className="card profile-section">
      <h2>Review your profile</h2>
      <p className="card-detail">
        {profile?.profile_confirmed_at
          ? 'Your profile has been reviewed. New edits require another review.'
          : 'Review your saved details before confirming your profile for future matching.'}
      </p>
      <button
        className="primary-button"
        disabled={!profile || !hasEvidence || busy || !!profile.profile_confirmed_at}
        onClick={() => {
          if (profile) void mutate(() => confirmProfile(profile));
        }}
      >
        {profile?.profile_confirmed_at ? 'Profile reviewed' : 'Confirm reviewed profile'}
      </button>
      {!hasEvidence && (
        <p className="field-hint">Record a skill, project or experience to enable confirmation.</p>
      )}
    </section>
  );
}

export function ProfilePage() {
  const data = useProfileData();
  const { user } = useAuth();
  if (data.loading && !data.loaded) return <LoadingState label="Loading your profile…" />;
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>My Profile</h1>
          <p>Manage your own career information and skill evidence.</p>
        </div>
        <Link className="secondary-button" to="/app/onboarding">
          Guided onboarding
        </Link>
      </header>
      {data.error && <ErrorState message={data.error} retry={() => void data.reload()} />}{' '}
      {data.loaded && (
        <>
          <Progress data={data} />
          <div className="profile-sections">
            <PersonalForm
              key={JSON.stringify([
                data.profile?.headline,
                data.profile?.summary,
                data.profile?.location_preference,
                user?.display_name,
              ])}
              data={data}
            />
            {data.profile ? (
              <>
                <GoalsForm
                  key={JSON.stringify([
                    data.profile.primary_role_id,
                    data.profile.target_role_ids,
                    data.profile.employment_preference,
                    data.profile.available_hours_per_week,
                  ])}
                  data={data}
                />
                <RecordSection kind="education" data={data} />
                <RecordSection kind="experience" data={data} />
                <ExperienceKnown data={data} />
                <RecordSection kind="projects" data={data} />
                <RecordSection kind="certifications" data={data} />
                <SkillsSection data={data} />
                <ProfileReview data={data} />
              </>
            ) : (
              <p className="empty-inline">
                Save your personal information to create a profile and add optional details.
              </p>
            )}
          </div>
        </>
      )}
    </>
  );
}

const steps = [
  'Personal information',
  'Education',
  'Skills',
  'Experience and projects',
  'Career goals',
];

export function OnboardingPage() {
  const data = useProfileData();
  const [step, setStep] = useState(0);
  const navigate = useNavigate();
  const location = useLocation();
  const { notice } = useAuth();
  const created =
    (location.state as { registered?: boolean } | null)?.registered ||
    notice === 'Account created successfully. Welcome to CareerCompass!';
  const next = () => setStep((value) => Math.min(value + 1, steps.length - 1));
  if (data.loading && !data.loaded) return <LoadingState label="Loading onboarding…" />;
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Build your candidate profile</h1>
          <p>Save what you know today. You can return to optional sections anytime.</p>
        </div>
        <Link className="secondary-button" to="/app/profile">
          My Profile
        </Link>
      </header>
      {created && (
        <p className="notice" role="status">
          Account created successfully. Welcome to CareerCompass!
        </p>
      )}
      {data.error && <ErrorState message={data.error} retry={() => void data.reload()} />}{' '}
      {data.loaded && (
        <>
          <Progress data={data} />
          <nav className="stepper" aria-label="Onboarding steps">
            {steps.map((label, index) => (
              <button
                key={label}
                type="button"
                className={`step ${index === step ? 'current-step' : ''}`}
                disabled={!data.profile && index > 0}
                aria-current={index === step ? 'step' : undefined}
                onClick={() => setStep(index)}
              >
                <span className="step-number">{index + 1}</span>
                {label}
              </button>
            ))}
          </nav>
          <div className="profile-sections">
            <div className="section-heading">
              <h2>{steps[step]}</h2>
              <span className="card-detail">Step {step + 1} of 5</span>
            </div>
            {step === 0 && <PersonalForm data={data} onSaved={next} />}{' '}
            {step === 1 && <RecordSection kind="education" data={data} />}{' '}
            {step === 2 && <SkillsSection data={data} />}{' '}
            {step === 3 && (
              <>
                <RecordSection kind="experience" data={data} />
                <ExperienceKnown data={data} />
                <RecordSection kind="projects" data={data} />
              </>
            )}{' '}
            {step === 4 && (
              <>
                <GoalsForm data={data} />
                <ProfileReview data={data} />
              </>
            )}
            <div className="step-actions">
              <button
                className="secondary-button"
                disabled={step === 0 || data.busy}
                onClick={() => setStep(step - 1)}
              >
                Back
              </button>
              {step > 0 && step < 4 && (
                <div className="form-actions">
                  <button className="secondary-button" disabled={data.busy} onClick={next}>
                    Skip for now
                  </button>
                  <button className="primary-button" disabled={data.busy} onClick={next}>
                    Continue
                  </button>
                </div>
              )}
              {step === 4 && (
                <button
                  className="primary-button"
                  disabled={data.busy}
                  onClick={() => navigate('/app')}
                >
                  Finish onboarding
                </button>
              )}
            </div>
          </div>
        </>
      )}
    </>
  );
}
