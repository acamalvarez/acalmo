import { ChevronDown, Code2 } from "lucide-react";
import { useState } from "react";
import type { Skill } from "../types/api";
import { Section } from "./Section";

interface SkillsProps {
  skills: Skill[];
}

export function Skills({ skills }: SkillsProps) {
  const [openIds, setOpenIds] = useState<Set<string>>(() => new Set(skills.map((s) => s.id)));

  const toggleSkill = (id: string) => {
    setOpenIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  return (
    <Section id="skills" eyebrow="02 / Skills" title="Technical Stack">
      <div className="grid gap-5 md:grid-cols-3">
        {skills.map((skill) => {
          const isOpen = openIds.has(skill.id);
          return (
            <div
              key={skill.id}
              className="flex flex-col rounded-2xl border border-slate-200 bg-white p-6 shadow-xs transition hover:border-teal-500/40 dark:border-slate-800 dark:bg-slate-900/70"
            >
              <button
                type="button"
                onClick={() => toggleSkill(skill.id)}
                aria-expanded={isOpen}
                className="flex w-full items-center justify-between text-left md:cursor-default"
              >
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-500/10 text-teal-600 dark:text-teal-400">
                    <Code2 aria-hidden="true" className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                      {skill.name}
                    </h3>
                    <p
                      suppressHydrationWarning
                      className="font-mono text-xs text-slate-500 dark:text-slate-400"
                    >
                      {skill.experience_label}
                    </p>
                  </div>
                </div>
                <ChevronDown
                  aria-hidden="true"
                  className={`h-5 w-5 text-slate-400 transition-transform md:hidden ${isOpen ? "rotate-180" : ""}`}
                />
              </button>

              <ul className={`mt-5 flex-wrap gap-2 ${isOpen ? "flex" : "hidden md:flex"}`}>
                {skill.subskills.map((sub) => (
                  <li
                    key={sub}
                    className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs font-medium text-slate-700 dark:border-slate-700/80 dark:bg-slate-800/80 dark:text-slate-200"
                  >
                    {sub}
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </Section>
  );
}
