import type { ReactNode } from "react";

export function Skeleton({ className }: { className?: string }) {
  return <div className={`skeleton ${className ?? ""}`} aria-hidden="true" />;
}

export function ErrorState({ title = "Something went wrong", message, onRetry }: { title?: string; message: string; onRetry?: () => void }) {
  return (
    <div className="state state--error" role="alert">
      <p className="state__title">{title}</p>
      <p className="state__body">{message}</p>
      {onRetry ? (
        <button type="button" className="button button--small" onClick={onRetry}>
          Try again
        </button>
      ) : null}
    </div>
  );
}

export function EmptyState({ title, message, children }: { title: string; message: string; children?: ReactNode }) {
  return (
    <div className="state">
      <p className="state__title">{title}</p>
      <p className="state__body">{message}</p>
      {children}
    </div>
  );
}

export function Status({ busy, error, children }: { busy?: boolean; error?: boolean; children?: ReactNode }) {
  if (!busy && !children) return null;
  return (
    <p className={`status${error ? " status--error" : ""}`} role="status" aria-live="polite">
      {busy ? <span className="spinner" aria-hidden="true" /> : null}
      {children}
    </p>
  );
}
