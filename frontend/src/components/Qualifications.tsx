import { Briefcase, Calendar, GraduationCap } from "lucide-react";
import { useState } from "react";
import type { Qualification } from "../types/api";
import { Section } from "./Section";

interface QualificationsProps {
  works: Qualification[];
  educations: Qualification[];
}

function QualificationTimeline({ items }: { items: Qualification[] }) {
  return (
    <ol className="relative ml-3 border-l border-slate-200 dark:border-slate-800">
      {items.map((item) => (
        <li key={item.id} className="mb-8 ml-7 last:mb-0">
          <span
            aria-hidden="true"
            className="absolute -left-[7px] mt-1.5 flex h-3.5 w-3.5 rounded-full border-2 border-white bg-teal-500 dark:border-[#090d16]"
          />
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900/70">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-lg font-semibold text-slate-900 dark:text-white">{item.title}</h3>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 font-mono text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                <Calendar aria-hidden="true" className="h-3.5 w-3.5 text-teal-600 dark:text-teal-400" />
                <time dateTime={item.start_date}>{item.years}</time>
              </span>
            </div>
            <p className="mt-1 text-sm font-medium text-teal-700 dark:text-teal-400">
              {item.subtitle}
            </p>
            {item.description && (
              <p className="mt-2.5 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                {item.description}
              </p>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}

export function Qualifications({ works, educations }: QualificationsProps) {
  const [tab, setTab] = useState<"work" | "edu">("work");

  const tabSwitcher = (
    <div
      role="tablist"
      aria-label="Qualification category"
      className="inline-flex rounded-xl border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900"
    >
      <button
        id="tab-work"
        type="button"
        role="tab"
        aria-selected={tab === "work"}
        aria-controls="panel-work"
        onClick={() => setTab("work")}
        className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition ${
          tab === "work"
            ? "bg-teal-600 text-white shadow-xs"
            : "text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white"
        }`}
      >
        <Briefcase aria-hidden="true" className="h-4 w-4" />
        Work
      </button>
      <button
        id="tab-edu"
        type="button"
        role="tab"
        aria-selected={tab === "edu"}
        aria-controls="panel-edu"
        onClick={() => setTab("edu")}
        className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition ${
          tab === "edu"
            ? "bg-teal-600 text-white shadow-xs"
            : "text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white"
        }`}
      >
        <GraduationCap aria-hidden="true" className="h-4 w-4" />
        Education
      </button>
    </div>
  );

  return (
    <Section
      id="experience"
      eyebrow="03 / Journey"
      title="Experience & Education"
      headerAction={tabSwitcher}
    >
      <div id="panel-work" role="tabpanel" aria-labelledby="tab-work" hidden={tab !== "work"}>
        <QualificationTimeline items={works} />
      </div>
      <div id="panel-edu" role="tabpanel" aria-labelledby="tab-edu" hidden={tab !== "edu"}>
        <QualificationTimeline items={educations} />
      </div>
    </Section>
  );
}
