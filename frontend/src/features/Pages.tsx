import { ArrowRight, Compass } from 'lucide-react';
import { Link } from 'react-router';
import { useTheme } from '../components/theme';
import type { Theme } from '../components/theme';
import { useAuth } from '../services/auth';
import { ChangePasswordForm, DeleteAccountForm } from './auth/AuthPages';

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
