import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { Wordmark } from "./layout/Wordmark";

/** Frame of the pages that are used while signed out. */
export function AccountPage({
  title,
  intro,
  children,
  footer,
}: {
  title: string;
  intro?: ReactNode;
  children: ReactNode;
  footer: ReactNode;
}) {
  return (
    <div className="mx-auto flex min-h-screen max-w-sm flex-col px-5 py-8">
      <Link to="/" aria-label="ResearchOS home" className="self-start">
        <Wordmark />
      </Link>
      <main className="my-auto py-10">
        <h1 className="text-3xl">{title}</h1>
        {intro && <p className="mt-2 text-muted">{intro}</p>}
        <div className="mt-7">{children}</div>
        <div className="mt-7 text-sm text-muted">{footer}</div>
      </main>
    </div>
  );
}

export const FormError = ({ message }: { message: string | null }) =>
  message && (
    <p
      role="alert"
      className="rounded-lg bg-danger/10 px-3 py-2.5 text-sm text-danger-text"
    >
      {message}
    </p>
  );
