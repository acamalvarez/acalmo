import { Cloud, Code2, FlaskConical } from "lucide-react";
import type { Profile } from "../types/api";
import { Section } from "./Section";

interface AboutProps {
  profile: Profile;
}

const FOCUS_ICONS = [Code2, Cloud, FlaskConical];

export function About({ profile }: AboutProps) {
  const paragraphs =
    profile.about_paragraphs && profile.about_paragraphs.length > 0
      ? profile.about_paragraphs
      : [profile.bio];
  const focusAreas = profile.focus_areas ?? [];
  const hasFocusAreas = focusAreas.length > 0;

  return (
    <Section id="about" eyebrow="01 / About" title="About Me">
      <div className={hasFocusAreas ? "grid gap-10 lg:grid-cols-12 lg:items-start" : "max-w-3xl"}>
        <div className={hasFocusAreas ? "lg:col-span-7" : undefined}>
          <div className="space-y-4">
            {paragraphs.map((paragraph, index) => (
              <p
                key={index}
                className="text-base leading-relaxed text-slate-600 sm:text-lg dark:text-slate-300"
              >
                {paragraph}
              </p>
            ))}
          </div>

          {profile.stats.length > 0 && (
            <div className="mt-8 grid grid-cols-3 gap-4">
              {profile.stats.map((stat) => (
                <div
                  key={stat.label}
                  className="rounded-2xl border border-slate-200 bg-white p-4 text-center shadow-xs dark:border-slate-800 dark:bg-slate-900/70"
                >
                  <div className="text-2xl font-bold text-teal-600 sm:text-3xl dark:text-teal-400">
                    {stat.value}
                  </div>
                  <div className="mt-1 text-xs font-medium text-slate-500 dark:text-slate-400">
                    {stat.label}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {hasFocusAreas && (
          <div className="space-y-4 lg:col-span-5">
            {focusAreas.map((area, index) => {
              const Icon = FOCUS_ICONS[index % FOCUS_ICONS.length];
              return (
                <article
                  key={area.title}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs transition hover:border-teal-500/40 dark:border-slate-800 dark:bg-slate-900/70"
                >
                  <div className="flex items-start gap-3.5">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-500/10 text-teal-600 dark:text-teal-400">
                      <Icon aria-hidden="true" className="h-5 w-5" />
                    </span>
                    <div>
                      <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                        {area.title}
                      </h3>
                      <p className="mt-1.5 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                        {area.description}
                      </p>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </Section>
  );
}
