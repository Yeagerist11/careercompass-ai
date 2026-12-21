import { AlertCircle, CircleDashed, LoaderCircle } from 'lucide-react';
import type { ReactNode } from 'react';

export function EmptyState({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="empty-state">
      <CircleDashed size={28} aria-hidden="true" />
      <h2>{title}</h2>
      <p>{children}</p>
    </section>
  );
}

export function LoadingState({ label }: { label: string }) {
  return (
    <span className="status-line" role="status">
      <LoaderCircle className="spinner" size={16} aria-hidden="true" />
      {label}
    </span>
  );
}

export function ErrorState({ message, retry }: { message: string; retry: () => void }) {
  return (
    <div className="error-state" role="alert">
      <AlertCircle size={18} aria-hidden="true" />
      <p>{message}</p>
      <button className="secondary-button" onClick={retry}>
        Retry
      </button>
    </div>
  );
}
