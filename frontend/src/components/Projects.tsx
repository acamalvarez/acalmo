import { ArrowRight, ExternalLink, Github } from "lucide-react";
import type { MouseEvent } from "react";
import type { Project } from "../types/api";
import { ResponsiveImage } from "./ResponsiveImage";
import { Section } from "./Section";

interface ProjectsProps {
  projects: Project[];
  onNavigate?: (href: string) => void;
}

export function Projects({ projects, onNavigate }: ProjectsProps) {
  const gridCols = projects.length >= 3 ? "md:grid-cols-2 lg:grid-cols-3" : "md:grid-cols-2";

  const handleCaseStudyClick = (event: MouseEvent<HTMLAnchorElement>, href: string) => {
    if (
      !onNavigate ||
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
    <Section id="projects" eyebrow="04 / Projects" title="Featured Work">
      <div className={`grid gap-6 ${gridCols}`}>
        {projects.map((project) => {
          const detailHref = `/projects/${project.id}`;
          const previewHighlights = project.highlights?.slice(0, 2) ?? [];
          return (
            <article
              key={project.id}
              className="group flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs transition hover:-translate-y-0.5 hover:border-teal-500/50 hover:shadow-md dark:border-slate-800 dark:bg-slate-900/70"
            >
              <div className="aspect-[16/10] overflow-hidden bg-slate-100 dark:bg-slate-950">
                <ResponsiveImage
                  src={project.image}
                  alt={project.image_alt || project.title}
                  width={768}
                  height={480}
                  sizes="(max-width: 768px) 100vw, (max-width: 1024px) 50vw, 560px"
                  loading="lazy"
                  decoding="async"
                  className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
                />
              </div>

              <div className="flex flex-1 flex-col p-6">
                {project.status && (
                  <p className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-wider text-teal-600 dark:text-teal-400">
                    {project.status}
                  </p>
                )}

                <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
                  <a
                    href={project.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="transition hover:text-teal-600 dark:hover:text-teal-400"
                  >
                    {project.title}
                  </a>
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                  {project.description}
                </p>

                {previewHighlights.length > 0 && (
                  <ul className="mt-3 space-y-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                    {previewHighlights.map((highlight) => (
                      <li key={highlight} className="flex items-start gap-2">
                        <span
                          aria-hidden="true"
                          className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-teal-500"
                        />
                        <span>{highlight}</span>
                      </li>
                    ))}
                  </ul>
                )}

                {project.tags.length > 0 && (
                  <ul className="mt-4 flex flex-wrap gap-1.5">
                    {project.tags.map((tag) => (
                      <li
                        key={tag}
                        className="rounded-md bg-teal-500/10 px-2.5 py-0.5 font-mono text-xs font-medium text-teal-700 dark:text-teal-300"
                      >
                        {tag}
                      </li>
                    ))}
                  </ul>
                )}

                <div className="mt-auto pt-5">
                  <div className="flex flex-wrap items-center gap-4 border-t border-slate-100 pt-4 dark:border-slate-800">
                    <a
                      href={project.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-600 transition hover:text-teal-500 dark:text-teal-400 dark:hover:text-teal-300"
                    >
                      View Project
                      <span className="sr-only"> — {project.title}</span>
                      <ExternalLink aria-hidden="true" className="h-3.5 w-3.5" />
                    </a>

                    {project.repo_url && project.repo_url !== project.url && (
                      <a
                        href={project.repo_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 transition hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                      >
                        <Github aria-hidden="true" className="h-3.5 w-3.5" />
                        Code
                        <span className="sr-only"> — {project.title}</span>
                      </a>
                    )}

                    <a
                      href={detailHref}
                      onClick={(event) => handleCaseStudyClick(event, detailHref)}
                      className="ml-auto inline-flex items-center gap-1 text-sm font-medium text-slate-600 transition hover:text-teal-600 dark:text-slate-300 dark:hover:text-teal-400"
                    >
                      Case Study
                      <span className="sr-only"> for {project.title}</span>
                      <ArrowRight aria-hidden="true" className="h-3.5 w-3.5" />
                    </a>
                  </div>
                </div>
              </div>
            </article>
          );
        })}
      </div>
    </Section>
  );
}
