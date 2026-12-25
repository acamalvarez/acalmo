import { ExternalLink, Github } from "lucide-react";
import type { Project } from "../types/api";
import { Section } from "./Section";

interface ProjectsProps {
  projects: Project[];
}

export function Projects({ projects }: ProjectsProps) {
  return (
    <Section id="projects" eyebrow="04 / Projects" title="Featured Work">
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {projects.map((project) => (
          <article
            key={project.id}
            className="group flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs transition hover:-translate-y-0.5 hover:border-teal-500/50 hover:shadow-md dark:border-slate-800 dark:bg-slate-900/70"
          >
            <div className="aspect-[16/10] overflow-hidden bg-slate-100 dark:bg-slate-950">
              <img
                src={project.image}
                alt={project.title}
                width={768}
                height={480}
                loading="lazy"
                decoding="async"
                className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
              />
            </div>

            <div className="flex flex-1 flex-col p-6">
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
              <p className="mt-2 flex-1 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                {project.description}
              </p>

              {project.tags.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {project.tags.map((tag) => (
                    <span
                      key={tag}
                      className="rounded-md bg-teal-500/10 px-2.5 py-0.5 font-mono text-xs font-medium text-teal-700 dark:text-teal-300"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              )}

              <div className="mt-5 flex items-center gap-4 border-t border-slate-100 pt-4 dark:border-slate-800">
                <a
                  href={project.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-600 transition hover:text-teal-500 dark:text-teal-400 dark:hover:text-teal-300"
                >
                  View Project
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
                  </a>
                )}
              </div>
            </div>
          </article>
        ))}
      </div>
    </Section>
  );
}
