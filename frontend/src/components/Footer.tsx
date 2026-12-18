import { ArrowUp } from "lucide-react";
import type { Profile } from "../types/api";
import { BrandMark } from "./BrandMark";

interface FooterProps {
  profile: Profile;
  showPublications?: boolean;
}

export function Footer({ profile, showPublications = true }: FooterProps) {
  return (
    <footer className="cv-auto border-t border-slate-200 bg-white py-12 dark:border-slate-800 dark:bg-slate-950">
      <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-6 px-4 sm:flex-row sm:px-6">
        <div className="flex items-center gap-3">
          <BrandMark className="h-7 w-7 shrink-0" />
          <div>
            <p className="text-lg font-bold text-slate-900 dark:text-white">{profile.name}</p>
            <p className="text-xs text-slate-500 dark:text-slate-400">{profile.role}</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-6 text-sm text-slate-600 dark:text-slate-400">
          <a href="#projects" className="hover:text-teal-600 dark:hover:text-teal-400">
            Projects
          </a>
          {showPublications && (
            <a href="#publications" className="hover:text-teal-600 dark:hover:text-teal-400">
              Publications
            </a>
          )}
          <a href="#contact" className="hover:text-teal-600 dark:hover:text-teal-400">
            Contact
          </a>
          <a
            href="#home"
            aria-label="Back to top"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 text-slate-500 transition hover:border-teal-500/40 hover:text-teal-600 dark:border-slate-800 dark:hover:text-teal-400"
          >
            <ArrowUp className="h-4 w-4" />
          </a>
        </div>
      </div>

      <p className="mt-8 text-center font-mono text-xs text-slate-400 dark:text-slate-500">
        &copy; {new Date().getFullYear()} {profile.brand}. Built with FastAPI, React &amp; Tailwind CSS.
      </p>
    </footer>
  );
}
