import { lazy, Suspense, useEffect } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router';
import { Shell } from './Shell';
import { modules } from './navigation';
import { Dashboard, Landing, ModulePage, SettingsPage } from '../features/Pages';
import { AuthPage } from '../features/auth/AuthPages';
import { OnboardingPage, ProfilePage } from '../features/profiles/ProfilePage';
import { ResumePage } from '../features/resumes/ResumePage';
import { GapPage } from '../features/jobs/GapPage';
import { AssessmentPage } from '../features/assessments/AssessmentPage';
import { RoadmapPage } from '../features/roadmaps/RoadmapPage';
import { EmptyState, LoadingState } from '../components/Feedback';
import { initializeAuth, useAuth } from '../services/auth';
import { Link } from 'react-router';

const JobPage = lazy(() =>
  import('../features/jobs/JobPage').then((module) => ({ default: module.JobPage })),
);
const SimulatorPage = lazy(() =>
  import('../features/simulator/SimulatorPage').then((module) => ({
    default: module.SimulatorPage,
  })),
);

function ProtectedShell() {
  const auth = useAuth();
  const location = useLocation();
  if (auth.status === 'loading')
    return (
      <main className="auth-page">
        <LoadingState label="Checking your session…" />
      </main>
    );
  if (!auth.user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return <Shell key={auth.user.id} />;
}

export function App() {
  useEffect(() => {
    initializeAuth();
  }, []);
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<AuthPage key="login" />} />
      <Route path="/register" element={<AuthPage key="register" registration />} />
      <Route path="/app" element={<ProtectedShell />}>
        <Route index element={<Dashboard />} />
        <Route path="onboarding" element={<OnboardingPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="resumes" element={<ResumePage />} />
        <Route path="gaps" element={<GapPage />} />
        <Route path="assessments" element={<AssessmentPage />} />
        <Route path="roadmap" element={<RoadmapPage />} />
        <Route
          path="simulator"
          element={
            <Suspense fallback={<LoadingState label="Loading simulator…" />}>
              <SimulatorPage />
            </Suspense>
          }
        />
        <Route
          path="jobs"
          element={
            <Suspense fallback={<LoadingState label="Loading job workspace…" />}>
              <JobPage />
            </Suspense>
          }
        />
        {modules
          .filter(
            ({ path }) =>
              ![
                '/app',
                '/app/profile',
                '/app/resumes',
                '/app/jobs',
                '/app/gaps',
                '/app/assessments',
                '/app/roadmap',
                '/app/simulator',
              ].includes(path),
          )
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
