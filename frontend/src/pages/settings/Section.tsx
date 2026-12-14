import type { ReactNode } from "react";

/** A group of settings: what it is about on the left, the controls on the right. */
export function Section({
  title,
  description,
  children,
}: {
  title: string;
  description?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="grid gap-x-10 gap-y-4 border-b py-7 first:pt-1 last:border-0 md:grid-cols-[16rem_minmax(0,28rem)]">
      <div>
        <h2 className="text-[17px]">{title}</h2>
        {description && <p className="mt-1 text-sm text-muted">{description}</p>}
      </div>
      <div className="min-w-0">{children}</div>
    </section>
  );
}
