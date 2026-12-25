import { ArrowLeft, ArrowRight, CheckCircle2, ChevronRight, ExternalLink, Github, Sparkles } from "lucide-react";
import type { MouseEvent } from "react";
import type { Profile, Project } from "../types/api";
import { ResponsiveImage } from "./ResponsiveImage";

interface ProjectDetailProps {
  project: Project;
  otherProjects: Project[];
  profile: Profile;
  onNavigate: (href: string) => void;
  onOpenChat: () => void;
}

export function ProjectDetail({
  project,
  otherProjects,
  profile,
  onNavigate,
  onOpenChat,
}: ProjectDetailProps) {
  const isDeployed = Boolean(project.url && project.url !== project.repo_url);
  const handleInternalLink = (event: MouseEvent<HTMLAnchorElement>, href: string) => {
    if (
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }
    event.preventDefault();
    onNavigate(href);
  };

  return (
    <article className="mx-auto max-w-4xl px-4 py-12 sm:px-6 sm:py-16">
      <nav aria-label="Breadcrumb" className="mb-8">
        <ol className="flex flex-wrap items-center gap-1.5 text-xs font-medium text-slate-500 dark:text-slate-400">
          <li>
            <a
              href="/"
              onClick={(event) => handleInternalLink(event, "/")}
              className="transition hover:text-teal-600 dark:hover:text-teal-400"
            >
              Home
            </a>
          </li>
          <li aria-hidden="true">
            <ChevronRight className="h-3.5 w-3.5" />
          </li>
          <li>
            <a
              href="/#projects"
              onClick={(event) => handleInternalLink(event, "/#projects")}
              className="transition hover:text-teal-600 dark:hover:text-teal-400"
            >
              Projects
            </a>
          </li>
          <li aria-hidden="true">
            <ChevronRight className="h-3.5 w-3.5" />
          </li>
          <li aria-current="page" className="text-slate-900 dark:text-slate-100">
            {project.title}
          </li>
        </ol>
      </nav>

      <header>
        {project.status && (
          <p className="mb-4 inline-flex items-center rounded-full border border-teal-600/20 bg-teal-50 px-3 py-1 font-mono text-xs font-semibold uppercase tracking-wider text-teal-800 dark:border-teal-400/20 dark:bg-teal-950/60 dark:text-teal-300">
            {project.status}
          </p>
        )}

        <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl lg:text-5xl dark:text-white">
          {project.title}
        </h1>

        <p className="mt-4 max-w-3xl text-lg leading-relaxed text-slate-600 dark:text-slate-300">
          {project.description}
        </p>

        <p className="mt-3 text-xs font-medium text-slate-500 dark:text-slate-400">
          Built by {profile.name}
        </p>

        <div className="mt-7 flex flex-wrap items-center gap-3">
          {isDeployed ? (
            <>
              <a
                href={project.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white shadow-sm shadow-teal-600/20 transition hover:bg-teal-500"
              >
                Launch Live App
                <ExternalLink aria-hidden="true" className="h-4 w-4" />
              </a>
              {project.repo_url && (
                <a
                  href={project.repo_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-800 transition hover:border-teal-500/50 hover:text-teal-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-teal-400/50 dark:hover:text-teal-300"
                >
                  <Github aria-hidden="true" className="h-4 w-4" />
                  View Source Code
                </a>
              )}
            </>
          ) : (
            <a
              href={project.repo_url || project.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-semibold text-white shadow-sm shadow-teal-600/20 transition hover:bg-teal-500"
            >
              <Github aria-hidden="true" className="h-4 w-4" />
              View on GitHub
            </a>
          )}

          <button
            type="button"
            onClick={onOpenChat}
            className="inline-flex items-center gap-2 rounded-xl px-4 py-3 text-sm font-medium text-slate-600 transition hover:bg-slate-200/60 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800/80 dark:hover:text-white"
          >
            <Sparkles aria-hidden="true" className="h-4 w-4 text-teal-600 dark:text-teal-400" />
            Ask AI Twin
          </button>
        </div>
      </header>

      <div className="mt-10 overflow-hidden rounded-2xl border border-slate-200 bg-white p-2 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <ResponsiveImage
          src={project.image}
          alt={project.image_alt || project.title}
          width={960}
          height={600}
          sizes="(max-width: 1024px) 100vw, 896px"
          fetchPriority="high"
          decoding="sync"
          className="aspect-[16/10] w-full rounded-xl object-cover"
        />
      </div>

      {project.tags.length > 0 && (
        <section aria-labelledby="project-stack-heading" className="mt-10">
          <h2
            id="project-stack-heading"
            className="font-mono text-xs font-semibold uppercase tracking-widest text-teal-600 dark:text-teal-400"
          >
            Tech Stack
          </h2>
          <ul className="mt-3 flex flex-wrap gap-2">
            {project.tags.map((tag) => (
              <li
                key={tag}
                className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-mono text-xs font-medium text-slate-700 dark:border-slate-700/80 dark:bg-slate-900 dark:text-slate-200"
              >
                {tag}
              </li>
            ))}
          </ul>
        </section>
      )}

      {project.highlights && project.highlights.length > 0 && (
        <section aria-labelledby="project-highlights-heading" className="mt-10">
          <h2
            id="project-highlights-heading"
            className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white"
          >
            Key Highlights
          </h2>
          <ul className="mt-4 space-y-3">
            {project.highlights.map((highlight) => (
              <li
                key={highlight}
                className="flex items-start gap-3 rounded-2xl border border-slate-200 bg-white p-4 text-sm leading-relaxed text-slate-700 shadow-xs dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-200"
              >
                <CheckCircle2
                  aria-hidden="true"
                  className="mt-0.5 h-5 w-5 shrink-0 text-teal-600 dark:text-teal-400"
                />
                <span>{highlight}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {otherProjects.length > 0 && (
        <section
          aria-labelledby="more-projects-heading"
          className="mt-12 border-t border-slate-200 pt-10 dark:border-slate-800"
        >
          <h2
            id="more-projects-heading"
            className="text-xl font-bold tracking-tight text-slate-900 dark:text-white"
          >
            More Projects
          </h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {otherProjects.map((other) => {
              const otherHref = `/projects/${other.id}`;
              return (
                <a
                  key={other.id}
                  href={otherHref}
                  onClick={(event) => handleInternalLink(event, otherHref)}
                  className="group flex items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 transition hover:border-teal-500/50 dark:border-slate-800 dark:bg-slate-900/70"
                >
                  <div>
                    <p className="font-semibold text-slate-900 transition group-hover:text-teal-600 dark:text-white dark:group-hover:text-teal-400">
                      {other.title}
                    </p>
                    <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                      {other.status || "Featured Project"}
                    </p>
                  </div>
                  <ArrowRight
                    aria-hidden="true"
                    className="h-4 w-4 shrink-0 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-teal-600 dark:group-hover:text-teal-400"
                  />
                </a>
              );
            })}
          </div>
        </section>
      )}

      <div className="mt-10 border-t border-slate-200 pt-8 dark:border-slate-800">
        <a
          href="/"
          onClick={(event) => handleInternalLink(event, "/")}
          className="inline-flex items-center gap-2 text-sm font-semibold text-teal-600 transition hover:text-teal-500 dark:text-teal-400 dark:hover:text-teal-300"
        >
          <ArrowLeft aria-hidden="true" className="h-4 w-4" />
          Back to Portfolio
        </a>
      </div>
    </article>
  );
}
