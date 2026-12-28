import { ArrowRight, CheckCircle2, Compass, Database, Server } from 'lucide-react';
import { Link, useOutletContext } from 'react-router';
import { modules } from '../app/navigation';
import type { CareerModule } from '../app/navigation';
import type { ShellContext } from '../app/Shell';
import { EmptyState, ErrorState, LoadingState } from '../components/Feedback';
import { useTheme } from '../components/theme';
import type { Theme } from '../components/theme';
import { useAuth } from '../services/auth';
import { completion } from './profiles/api';
import { useProfileData } from './profiles/useProfileData';
import { ChangePasswordForm, DeleteAccountForm } from './auth/AuthPages';

export function Dashboard() {
  const { connection, database, refresh } = useOutletContext<ShellContext>();
  const { user } = useAuth();
  const data = useProfileData(false);
  const progress = completion(data.profile);
  const role = data.roles.find((item) => item.id === data.profile?.primary_role_id);
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Dashboard</h1>
          <p>Manage your career profile and explore your next steps.</p>
        </div>
        <Link className="secondary-button" to="/app/profile">
          My Profile
        </Link>
      </header>
      <section className="welcome-panel">
        <div className="welcome-icon">
          <Compass size={28} aria-hidden="true" />
        </div>
        <div>
          <h2>Welcome, {user?.display_name}</h2>
          <p>Build a complete profile to prepare for future job matching and skill-gap analysis.</p>
        </div>
      </section>
      {data.loading && !data.loaded ? (
        <LoadingState label="Loading profile summary…" />
      ) : data.error ? (
        <ErrorState message={data.error} retry={() => void data.reload()} />
      ) : (
        <>
          <div className="dashboard-summary">
            <section className="card">
              <h2>Target career role</h2>
              <p className="summary-value">{role?.title || 'Not selected'}</p>
              <p className="card-detail">Your saved primary career goal.</p>
            </section>
            <section className="card">
              <h2>Profile completion</h2>
              <p className="summary-value">{progress.percent}%</p>
              <progress aria-label="Profile completion" max={100} value={progress.percent} />
              <p className="card-detail">{progress.completed} of 5 saved milestones</p>
            </section>
            <section className="card">
              <h2>Recorded skills</h2>
              <p className="summary-value">{data.profile?.skills.length || 0}</p>
              <p className="card-detail">Skill evidence in your profile.</p>
            </section>
          </div>
          <section className="card dashboard-next">
            <div>
              <h2>{progress.next ? `Next: ${progress.next}` : 'Review your profile'}</h2>
              <p className="card-detail">
                {progress.next
                  ? 'Complete your next saved milestone, or skip optional information.'
                  : 'Your five profile milestones are saved.'}
              </p>
            </div>
            <Link
              className="primary-button"
              to={progress.next ? '/app/onboarding' : '/app/profile'}
            >
              {data.profile ? 'Continue onboarding' : 'Start onboarding'} <ArrowRight size={17} />
            </Link>
          </section>
        </>
      )}
      <div className="dashboard-grid">
        <section className="card">
          <div className="card-title">
            <Server size={20} aria-hidden="true" />
            <h2>API connection</h2>
          </div>
          {connection === 'checking' ? (
            <LoadingState label="Checking backend…" />
          ) : connection === 'connected' ? (
            <div className="status-line success">
              <CheckCircle2 size={18} />
              CareerCompass API is healthy
            </div>
          ) : (
            <ErrorState message="The backend could not be reached." retry={() => void refresh()} />
          )}
          <p className="card-detail">Live response from the application health endpoint.</p>
        </section>
        <section className="card">
          <div className="card-title">
            <Database size={20} aria-hidden="true" />
            <h2>Database readiness</h2>
          </div>
          {database ? (
            <>
              <p className={database.status === 'ready' ? 'success' : 'danger'}>
                {database.status === 'ready' ? 'Database ready' : 'Database unavailable'}
              </p>
              <p className="card-detail">
                {database.database === 'sqlite'
                  ? 'SQLite · temporary local fallback. PostgreSQL verification is pending.'
                  : `${database.database} · live readiness response.`}
              </p>
            </>
          ) : (
            <p className="card-detail">
              {connection === 'checking'
                ? 'Checking database…'
                : 'Readiness has not been confirmed.'}
            </p>
          )}
        </section>
      </div>
      <section className="feature-section">
        <div className="section-heading">
          <h2>Career workflow</h2>
          <p>Explore current and upcoming features</p>
        </div>
        <div className="feature-grid">
          {modules
            .filter(
              (module) => !['/app', '/app/settings', '/app/applications'].includes(module.path),
            )
            .map(({ path, title, icon: Icon, description }) => (
              <Link key={path} to={path} className="feature-card">
                <div className="feature-icon">
                  <Icon size={20} />
                </div>
                <h3>{title}</h3>
                <p>{description}</p>
                <span className="feature-footer">
                  {path === '/app/profile'
                    ? 'Open profile'
                    : path === '/app/resumes'
                      ? 'Analyze resume'
                      : path === '/app/jobs'
                        ? 'Match jobs'
                        : path === '/app/gaps'
                          ? 'Review skill gaps'
                          : path === '/app/assessments'
                            ? 'Assess skills'
                            : path === '/app/roadmap'
                              ? 'Plan learning'
                              : path === '/app/simulator'
                                ? 'Simulate improvements'
                                : 'Planned'}
                  <ArrowRight size={17} />
                </span>
              </Link>
            ))}
        </div>
      </section>
    </>
  );
}

export function ModulePage({ module }: { module: CareerModule }) {
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>{module.title}</h1>
          <p>{module.description}</p>
        </div>
        <span className="stage-label">Planned feature</span>
      </header>
      <EmptyState title={`${module.title} is in development`}>
        This page is a Stage 3 route foundation. Its career data and actions will be implemented in
        the build stage.
      </EmptyState>
      <Link className="secondary-button return-link" to="/app">
        Back to dashboard
      </Link>
    </>
  );
}

export function SettingsPage() {
  const { theme, setTheme } = useTheme();
  return (
    <>
      <header className="page-heading">
        <div>
          <h1>Settings</h1>
          <p>Customize your workspace appearance.</p>
        </div>
      </header>
      <section className="card settings-card">
        <h2>Appearance</h2>
        <fieldset>
          <legend>Color theme</legend>
          <div className="theme-options">
            {(['system', 'light', 'dark'] as const).map((option: Theme) => (
              <label key={option}>
                <input
                  type="radio"
                  name="theme"
                  checked={theme === option}
                  onChange={() => setTheme(option)}
                />
                {option[0]?.toUpperCase()}
                {option.slice(1)}
              </label>
            ))}
          </div>
        </fieldset>
      </section>
      <ChangePasswordForm />
      <DeleteAccountForm />
    </>
  );
}

export function Landing() {
  const auth = useAuth();
  return (
    <div className="landing">
      <header className="landing-header">
        <Link to="/" className="brand">
          <span className="brand-mark">
            <Compass size={22} />
          </span>
          CareerCompass AI
        </Link>
        <div className="form-actions">
          {auth.user ? (
            <Link to="/app" className="primary-button">
              Open workspace <ArrowRight size={18} />
            </Link>
          ) : (
            <>
              <Link to="/login" className="secondary-button">
                Sign in
              </Link>
              <Link to="/register" className="primary-button">
                Create account <ArrowRight size={18} />
              </Link>
            </>
          )}
        </div>
      </header>
      <main className="landing-main">
        <div className="landing-copy">
          <h1>
            Understand your skills.
            <br />
            Discover your gaps.
            <br />
            Build your career.
          </h1>
          <p>
            A focused workspace for reviewing your resume, matching career opportunities and
            planning what to learn next.
          </p>
          <Link className="primary-button" to={auth.user ? '/app' : '/register'}>
            {auth.user ? 'Open workspace' : 'Build your profile'} <ArrowRight size={18} />
          </Link>
          <p className="card-detail">
            Analyze your resume, compare saved jobs and assess your knowledge in six skills.
          </p>
        </div>
        <div className="landing-workflow card">
          <Compass size={36} />
          <h2>Your career workflow</h2>
          {[
            'Review your profile',
            'Match job requirements',
            'Identify skill gaps',
            'Plan your learning',
          ].map((step) => (
            <div className="workflow-step" key={step}>
              <span className="stage-dot" />
              {step}
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
