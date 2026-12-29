import { useState } from 'react';
import type { FormEvent } from 'react';
import { Compass, Eye, EyeOff, ShieldCheck } from 'lucide-react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router';
import {
  changePassword,
  deleteAccount,
  errorMessage,
  login,
  register,
  useAuth,
} from '../../services/auth';
import { LoadingState } from '../../components/Feedback';

const MIN_PASSWORD_LENGTH = 8;

export function PasswordInput({
  label,
  value,
  onChange,
  autoComplete = 'current-password',
  minimum = 1,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete?: string;
  minimum?: number;
}) {
  const [visible, setVisible] = useState(false);
  return (
    <label className="form-field">
      <span>{label}</span>
      <span className="password-control">
        <input
          required
          minLength={minimum}
          maxLength={128}
          type={visible ? 'text' : 'password'}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          autoComplete={autoComplete}
        />
        <button
          type="button"
          className="icon-button password-toggle"
          aria-label={`${visible ? 'Hide' : 'Show'} ${label.toLowerCase()}`}
          onClick={() => setVisible(!visible)}
        >
          {visible ? <EyeOff size={18} /> : <Eye size={18} />}
        </button>
      </span>
    </label>
  );
}

export function AuthPage({ registration = false }: { registration?: boolean }) {
  const auth = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const requested = (location.state as { from?: string } | null)?.from;
  const destination =
    requested && (requested === '/app' || requested.startsWith('/app/')) ? requested : '/app';

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError('');
    if (registration && password !== confirm) {
      setError('Passwords do not match.');
      return;
    }
    if (registration && (!name.trim() || password.length < MIN_PASSWORD_LENGTH)) {
      setError(
        `Enter your full name and a password with at least ${MIN_PASSWORD_LENGTH} characters.`,
      );
      return;
    }
    setBusy(true);
    try {
      if (registration) {
        await register(name.trim(), email.trim(), password);
        navigate('/app/onboarding', { replace: true, state: { registered: true } });
      } else {
        await login(email.trim(), password);
        navigate(destination, { replace: true });
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (auth.status === 'authenticated' && !busy)
    return <Navigate to={registration ? '/app/onboarding' : destination} replace />;
  return (
    <div className="auth-page">
      <Link className="brand" to="/">
        <span className="brand-mark">
          <Compass size={22} />
        </span>
        CareerCompass AI
      </Link>
      <section className="card auth-card auth-form-card">
        <div className="auth-heading">
          <h1>{registration ? 'Create your account' : 'Welcome back'}</h1>
          <p>
            {registration
              ? 'Start building your personal career profile.'
              : 'Sign in to your CareerCompass workspace.'}
          </p>
        </div>
        {auth.notice && (
          <p className="notice" role="status">
            {auth.notice}
          </p>
        )}
        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}
        <form className="form-stack" onSubmit={submit}>
          {registration && (
            <label className="form-field">
              Full name
              <input
                autoComplete="name"
                required
                maxLength={120}
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
          )}
          <label className="form-field">
            Email address
            <input
              type="email"
              autoComplete="email"
              required
              maxLength={254}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>
          <PasswordInput
            label="Password"
            value={password}
            onChange={setPassword}
            autoComplete={registration ? 'new-password' : 'current-password'}
            minimum={registration ? MIN_PASSWORD_LENGTH : 1}
          />
          {registration && (
            <>
              <p className="field-hint">
                Use at least {MIN_PASSWORD_LENGTH} characters. Avoid common passwords and personal
                details.
              </p>
              <PasswordInput
                label="Confirm password"
                value={confirm}
                onChange={setConfirm}
                autoComplete="new-password"
                minimum={MIN_PASSWORD_LENGTH}
              />
            </>
          )}
          <button
            className="primary-button full-width"
            disabled={busy || auth.status === 'loading'}
            type="submit"
          >
            {busy ? (
              <LoadingState label={registration ? 'Creating account…' : 'Signing in…'} />
            ) : registration ? (
              'Create account'
            ) : (
              'Sign in'
            )}
          </button>
        </form>
        <p className="auth-switch">
          {registration ? 'Already have an account?' : 'New to CareerCompass?'}{' '}
          <Link to={registration ? '/login' : '/register'}>
            {registration ? 'Sign in' : 'Create account'}
          </Link>
        </p>
        <p className="auth-security">
          <ShieldCheck size={16} /> Your profile is private to your account.
        </p>
      </section>
    </div>
  );
}

export function ChangePasswordForm() {
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event: FormEvent) {
    event.preventDefault();
    setError('');
    if (next !== confirm || next.length < MIN_PASSWORD_LENGTH) {
      setError(`Enter matching new passwords with at least ${MIN_PASSWORD_LENGTH} characters.`);
      return;
    }
    setBusy(true);
    try {
      await changePassword(current, next);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="card account-card">
      <h2>Change password</h2>
      <p className="card-detail">Changing your password signs you out of all sessions.</p>
      <form className="form-stack" onSubmit={submit}>
        <PasswordInput label="Current password" value={current} onChange={setCurrent} />
        <PasswordInput
          label="New password"
          value={next}
          onChange={setNext}
          minimum={MIN_PASSWORD_LENGTH}
          autoComplete="new-password"
        />
        <PasswordInput
          label="Confirm new password"
          value={confirm}
          onChange={setConfirm}
          minimum={MIN_PASSWORD_LENGTH}
          autoComplete="new-password"
        />
        {error && (
          <p role="alert" className="form-error">
            {error}
          </p>
        )}
        <button className="primary-button" disabled={busy}>
          {busy ? 'Changing…' : 'Change password'}
        </button>
      </form>
    </section>
  );
}

export function DeleteAccountForm() {
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event: FormEvent) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await deleteAccount(password);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="card account-card">
      <h2>Delete account</h2>
      <p className="card-detail">
        Permanently remove your account, profile, and saved personal information.
      </p>
      {!open ? (
        <button className="danger-button" onClick={() => setOpen(true)}>
          Delete my account
        </button>
      ) : (
        <form className="form-stack" onSubmit={submit}>
          <p className="form-error">
            This action permanently deletes your account. Confirm your password to continue.
          </p>
          <PasswordInput label="Confirm account password" value={password} onChange={setPassword} />
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
          <div className="form-actions">
            <button
              type="button"
              className="secondary-button"
              disabled={busy}
              onClick={() => {
                setOpen(false);
                setPassword('');
                setError('');
              }}
            >
              Cancel
            </button>
            <button className="danger-button" disabled={busy}>
              {busy ? 'Deleting…' : 'Confirm account deletion'}
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
