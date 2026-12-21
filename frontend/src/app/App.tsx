import { Route, Routes } from 'react-router';
import { Shell } from './Shell';
import { modules } from './navigation';
import { AuthPlaceholder, Dashboard, Landing, ModulePage, SettingsPage } from '../features/Pages';
import { EmptyState } from '../components/Feedback';
import { Link } from 'react-router';

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<AuthPlaceholder />} />
      <Route path="/register" element={<AuthPlaceholder registration />} />
      <Route path="/app" element={<Shell />}>
        <Route index element={<Dashboard />} />
        {modules
          .filter(({ path }) => path !== '/app')
          .map((module) => (
            <Route
              key={module.path}
              path={module.path.replace('/app/', '')}
              element={
                module.path === '/app/settings' ? <SettingsPage /> : <ModulePage module={module} />
              }
            />
          ))}
        <Route
          path="*"
          element={
            <>
              <EmptyState title="Page not available">
                This route is not part of the current workspace.
              </EmptyState>
              <Link to="/app" className="secondary-button return-link">
                Return to dashboard
              </Link>
            </>
          }
        />
      </Route>
      <Route
        path="*"
        element={
          <div className="auth-page">
            <EmptyState title="Page not found">Choose the home page to continue.</EmptyState>
            <Link to="/" className="secondary-button">
              Home
            </Link>
          </div>
        }
      />
    </Routes>
  );
}
