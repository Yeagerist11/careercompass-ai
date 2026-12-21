import { ArrowRight, CheckCircle2, Compass, Database, Server, Wrench } from 'lucide-react';
import { Link, useOutletContext } from 'react-router';
import { modules } from '../app/navigation';
import type { CareerModule } from '../app/navigation';
import type { ShellContext } from '../app/Shell';
import { EmptyState, ErrorState, LoadingState } from '../components/Feedback';
import { useTheme } from '../components/theme';
import type { Theme } from '../components/theme';

export function Dashboard() {
  const { connection, database, refresh } = useOutletContext<ShellContext>();
  return (
    <>
      <header className="page-heading">
        <div>
          <p className="eyebrow">Development workspace</p>
          <h1>Dashboard</h1>
          <p>CareerCompass AI is being set up for your career development workflow.</p>
        </div>
        <span className="stage-label">Stage 3 · Setup</span>
      </header>
      <section className="welcome-panel">
        <div className="welcome-icon">
          <Compass size={28} aria-hidden="true" />
        </div>
        <div>
          <h2>Understand your skills. Build your career.</h2>
          <p>
            Explore the workspace structure. Career features will become available as implementation
            progresses.
          </p>
        </div>
      </section>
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
          <p>Planned workspace modules</p>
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
                  Planned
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
      <EmptyState title="Account and privacy controls">
        Account management will be implemented with the authentication and profile features.
      </EmptyState>
    </>
  );
}

export function Landing() {
  return (
    <div className="landing">
      <header className="landing-header">
        <Link to="/" className="brand">
          <span className="brand-mark">
            <Compass size={22} />
          </span>
          CareerCompass AI
        </Link>
        <Link to="/app" className="primary-button">
          Open workspace <ArrowRight size={18} />
        </Link>
      </header>
      <main className="landing-main">
        <div className="landing-copy">
          <span className="stage-label">
            <Wrench size={14} /> Development preview
          </span>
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
          <Link className="primary-button" to="/app">
            Explore workspace <ArrowRight size={18} />
          </Link>
          <p className="card-detail">Authentication and career features are planned for Stage 4.</p>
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

export function AuthPlaceholder({ registration }: { registration?: boolean }) {
  return (
    <div className="auth-page">
      <Link className="brand" to="/">
        <span className="brand-mark">
          <Compass size={22} />
        </span>
        CareerCompass AI
      </Link>
      <section className="card auth-card">
        <h1>{registration ? 'Create account' : 'Sign in'}</h1>
        <p>Authentication screens and secure account flows will be implemented in Stage 4.</p>
        <Link className="primary-button" to="/app">
          Open development workspace
        </Link>
      </section>
    </div>
  );
}
