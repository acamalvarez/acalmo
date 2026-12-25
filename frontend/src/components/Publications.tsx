import { ArrowUpRight, BookOpen } from "lucide-react";
import type { Publication } from "../types/api";
import { Section } from "./Section";

interface PublicationsProps {
  publications: Publication[];
}

export function Publications({ publications }: PublicationsProps) {
  if (publications.length === 0) return null;

  return (
    <Section id="publications" eyebrow="05 / Research" title="Publications">
      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {publications.map((pub) => (
          <article
            key={pub.id}
            className="group flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-xs transition hover:border-teal-500/50 hover:shadow-md dark:border-slate-800 dark:bg-slate-900/70"
          >
            <div>
              <div className="mb-4 flex items-center justify-between">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-500/10 text-teal-600 dark:text-teal-400">
                  <BookOpen aria-hidden="true" className="h-4 w-4" />
                </span>
                {pub.year && (
                  <time
                    dateTime={String(pub.year)}
                    className="font-mono text-xs text-slate-500 dark:text-slate-400"
                  >
                    {pub.year}
                  </time>
                )}
              </div>
              <h3 className="text-base font-semibold leading-snug text-slate-900 dark:text-white">
                <a
                  href={pub.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="transition hover:text-teal-600 dark:hover:text-teal-400"
                >
                  {pub.title}
                </a>
              </h3>
              {pub.venue && (
                <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">{pub.venue}</p>
              )}
            </div>

            <a
              href={pub.url}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-5 inline-flex items-center gap-1 text-xs font-semibold text-teal-600 transition hover:text-teal-500 dark:text-teal-400 dark:hover:text-teal-300"
            >
              Read Paper
              <span className="sr-only">: {pub.title}</span>
              <ArrowUpRight
                aria-hidden="true"
                className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
              />
            </a>
          </article>
        ))}
      </div>
    </Section>
  );
}
