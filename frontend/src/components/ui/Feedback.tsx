import { AlertTriangle, Loader2, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { errorMessage } from "@/lib/api";
import { cn } from "@/lib/cn";
import { buttonClass } from "./buttonClass";

export function Spinner({ className }: { className?: string }) {
  return <Loader2 aria-hidden className={cn("size-5 animate-spin", className)} />;
}

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn("animate-pulse rounded-lg bg-card", className)} />;
}

/** Placeholder rows while a list loads. */
export function SkeletonList({
  rows = 5,
  className = "h-20",
}: {
  rows?: number;
  className?: string;
}) {
  return (
    <div role="status" aria-label="Loading" className="space-y-3">
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} className={className} />
      ))}
    </div>
  );
}

export function EmptyState({
  icon: Icon,
  title,
  heading: Heading = "h2",
  children,
  action,
}: {
  icon: LucideIcon;
  title: string;
  heading?: "h1" | "h2";
  children?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center px-6 py-16 text-center">
      <Icon aria-hidden className="mb-4 size-8 text-muted" strokeWidth={1.5} />
      <Heading className="text-lg">{title}</Heading>
      {children && <p className="mt-1 max-w-md text-muted">{children}</p>}
      {action && <div className="mt-5 flex flex-wrap justify-center gap-2">{action}</div>}
    </div>
  );
}

export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  return (
    <div role="alert" className="flex flex-col items-center px-6 py-16 text-center">
      <AlertTriangle aria-hidden className="mb-4 size-8 text-danger" strokeWidth={1.5} />
      <h2 className="text-lg">This could not be loaded</h2>
      <p className="mt-1 max-w-md text-muted">{errorMessage(error)}</p>
      {retry && (
        <button
          type="button"
          className={buttonClass("secondary", "md", "mt-5")}
          onClick={retry}
        >
          Try again
        </button>
      )}
    </div>
  );
}

interface QueryLike<T> {
  data: T | undefined;
  error: unknown;
  refetch: () => unknown;
}

/** Shows a skeleton, then the data, or what went wrong. Never a blank screen. */
export function Loaded<T>({
  query,
  skeleton = <SkeletonList />,
  children,
}: {
  query: QueryLike<T>;
  skeleton?: ReactNode;
  children: (data: T) => ReactNode;
}) {
  if (query.data !== undefined) return <>{children(query.data)}</>;
  if (query.error) {
    return <ErrorState error={query.error} retry={() => void query.refetch()} />;
  }
  return <>{skeleton}</>;
}
