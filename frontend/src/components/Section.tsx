import type { ReactNode, Ref } from "react";

interface SectionProps {
  id: string;
  eyebrow: string;
  title: string;
  headerAction?: ReactNode;
  children: ReactNode;
  ref?: Ref<HTMLElement>;
}

export function Section({ id, eyebrow, title, headerAction, children, ref }: SectionProps) {
  return (
    <section
      ref={ref}
      id={id}
      className="cv-auto scroll-mt-20 border-t border-slate-200/80 py-20 dark:border-slate-800/80"
    >
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div
          className={
            headerAction
              ? "mb-10 flex flex-col justify-between gap-4 sm:flex-row sm:items-end"
              : "mb-12"
          }
        >
          <div>
            <p className="font-mono text-xs font-semibold uppercase tracking-widest text-teal-600 dark:text-teal-400">
              {eyebrow}
            </p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              {title}
            </h2>
          </div>
          {headerAction}
        </div>
        {children}
      </div>
    </section>
  );
}
