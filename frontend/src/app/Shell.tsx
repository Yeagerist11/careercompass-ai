import { useRef, useState } from 'react';
import {
  Compass,
  LogOut,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  Sun,
  X,
} from 'lucide-react';
import { Link, NavLink, Outlet } from 'react-router';
import { modules } from './navigation';
import { useTheme } from '../components/theme';
import { useApiStatus } from '../services/useApiStatus';
import { errorMessage, logout, useAuth } from '../services/auth';

export type ShellContext = ReturnType<typeof useApiStatus>;

function Brand() {
  return (
    <Link to="/app" className="brand">
      <span className="brand-mark">
        <Compass size={22} aria-hidden="true" />
      </span>
      <span className="brand-name">
        CareerCompass <span>AI</span>
      </span>
    </Link>
  );
}

function Navigation({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav aria-label="Main navigation" className="navigation">
      {modules.map(({ path, title, icon: Icon }) => (
        <NavLink
          key={path}
          to={path}
          end={path === '/app'}
          className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
          onClick={onNavigate}
          title={title}
        >
          <Icon size={19} aria-hidden="true" />
          <span className="nav-label">{title}</span>
        </NavLink>
      ))}
    </nav>
  );
}

export function Shell() {
  const [collapsed, setCollapsed] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [logoutError, setLogoutError] = useState('');
  const { user } = useAuth();
  const mobileMenu = useRef<HTMLDialogElement>(null);
  const { dark, setTheme } = useTheme();
  const status = useApiStatus();
  const connectionLabel =
    status.connection === 'checking'
      ? 'Checking API'
      : status.connection === 'connected'
        ? 'API connected'
        : 'API offline';
  async function signOut() {
    setSigningOut(true);
    setLogoutError('');
    try {
      await logout();
    } catch (error) {
      setLogoutError(errorMessage(error));
    } finally {
      setSigningOut(false);
    }
  }
  return (
    <div className={`app-shell${collapsed ? ' collapsed' : ''}`}>
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <aside className="sidebar">
        <div className="sidebar-heading">
          <Brand />
          <button
            className="icon-button collapse-button"
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            onClick={() => setCollapsed(!collapsed)}
          >
            {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
          </button>
        </div>
        <Navigation />
        <div className="sidebar-note">
          <span className="stage-dot" />
          <span className="nav-label">Career workspace</span>
        </div>
      </aside>
      <dialog ref={mobileMenu} className="mobile-dialog" aria-label="Navigation">
        <div className="sidebar-heading">
          <Brand />
          <button
            className="icon-button"
            aria-label="Close navigation"
            onClick={() => mobileMenu.current?.close()}
          >
            <X size={20} />
          </button>
        </div>
        <Navigation onNavigate={() => mobileMenu.current?.close()} />
      </dialog>
      <div className="workspace">
        <header className="topbar">
          <button
            className="icon-button mobile-toggle"
            aria-label="Open navigation"
            onClick={() => mobileMenu.current?.showModal()}
          >
            <Menu size={22} />
          </button>
          <Link to="/" className="workspace-label">
            Career workspace
          </Link>
          <div className="topbar-actions">
            <span className={`connection ${status.connection}`} role="status">
              <span className="status-dot" />
              {connectionLabel}
            </span>
            <button
              className="icon-button"
              onClick={() => void status.refresh()}
              aria-label="Refresh API connection"
              title="Refresh API connection"
            >
              <RefreshCw size={17} />
            </button>
            <button
              className="icon-button"
              onClick={() => setTheme(dark ? 'light' : 'dark')}
              aria-label={dark ? 'Switch to light theme' : 'Switch to dark theme'}
            >
              {dark ? <Sun size={19} /> : <Moon size={19} />}
            </button>
            <Link to="/app/profile" className="header-user" aria-label="My account">
              {user?.display_name}
            </Link>
            <button
              type="button"
              className="icon-button"
              aria-label="Sign out"
              title="Sign out"
              disabled={signingOut}
              onClick={() => void signOut()}
            >
              <LogOut size={19} />
            </button>
          </div>
        </header>
        <main className="main-content" id="main-content">
          {logoutError && (
            <p role="alert" className="form-error">
              {logoutError} Please retry sign out.
            </p>
          )}
          <Outlet context={status} />
        </main>
      </div>
    </div>
  );
}
