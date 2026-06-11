import type { ReactNode } from 'react';

/** Status badge — callers supply their own status→color map. */
export function StatusBadge({
  status,
  colorClass = 'bg-gray-100 text-gray-600',
}: {
  status: string;
  colorClass?: string;
}) {
  return (
    <span
      className={`inline-flex rounded-full px-2 py-0.5 text-xs font-semibold capitalize leading-5 ${colorClass}`}
    >
      {status}
    </span>
  );
}

export function DetailLoading() {
  return (
    <div className="flex h-64 items-center justify-center">
      <div className="h-8 w-8 animate-spin rounded-full border-b-2 border-indigo-600" />
    </div>
  );
}

export function DetailError({
  title,
  message,
  onBack,
  backLabel,
}: {
  title: string;
  message: string;
  onBack?: () => void;
  backLabel?: string;
}) {
  return (
    <div className="rounded-lg border border-red-100 bg-red-50 p-6 shadow-sm">
      <h2 className="mb-2 text-lg font-bold text-red-800">{title}</h2>
      <p className="mb-4 text-red-600">{message}</p>
      {onBack && (
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center rounded-md border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 shadow-sm hover:bg-gray-50"
        >
          ← {backLabel ?? 'Back'}
        </button>
      )}
    </div>
  );
}

/**
 * Page shell with a back button and centered content.
 * Uses a plain button/anchor for back navigation to avoid routing dependencies.
 */
export function DetailShell({
  backHref,
  onBack,
  backLabel,
  children,
  maxWidthClass = 'max-w-5xl',
}: {
  /** If provided, renders an <a> tag for back navigation. */
  backHref?: string;
  /** If provided, renders a <button> for back navigation. */
  onBack?: () => void;
  backLabel: string;
  children: ReactNode;
  maxWidthClass?: string;
}) {
  const backEl =
    backHref != null ? (
      <a
        href={backHref}
        className="mb-6 inline-flex items-center text-gray-500 transition-colors hover:text-gray-900"
      >
        ← {backLabel}
      </a>
    ) : onBack != null ? (
      <button
        type="button"
        onClick={onBack}
        className="mb-6 inline-flex items-center text-gray-500 transition-colors hover:text-gray-900"
      >
        ← {backLabel}
      </button>
    ) : null;

  return (
    <div className={`${maxWidthClass} mx-auto px-4 py-8`}>
      {backEl}
      {children}
    </div>
  );
}
