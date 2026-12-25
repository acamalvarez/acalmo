import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { parse } from "yaml";

const FRONTEND_DIR = path.resolve(import.meta.dirname, "..");
const DIST_DIR = path.join(FRONTEND_DIR, "dist");
const SSR_DIR = path.join(FRONTEND_DIR, "dist-ssr");
const DATA_DIR = process.env.PORTFOLIO_DATA_DIR
  ? path.resolve(process.env.PORTFOLIO_DATA_DIR)
  : path.resolve(FRONTEND_DIR, "../backend/data");

const ROOT_PLACEHOLDER = '<div id="root"></div>';

function readYaml(fileName) {
  const filePath = path.join(DATA_DIR, fileName);
  const raw = fs.readFileSync(filePath, "utf-8");
  return parse(raw);
}

function escapeHtmlAttr(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function computeExperienceLabel(startDateStr, endDateStr) {
  const startYear = Number(String(startDateStr).slice(0, 4));
  const endYear = endDateStr ? Number(String(endDateStr).slice(0, 4)) : new Date().getUTCFullYear();
  const years = Math.max(endYear - startYear, 1);
  const unit = years === 1 ? "year" : "years";
  return `More than ${years} ${unit}`;
}

function computeYears(startDateStr, endDateStr) {
  const startYear = String(startDateStr).slice(0, 4);
  const endLabel = endDateStr ? String(endDateStr).slice(0, 4) : "Present";
  return `${startYear} - ${endLabel}`;
}

function loadPortfolioData() {
  const profile = readYaml("profile.yaml") ?? {};
  const projectsRaw = readYaml("projects.yaml") ?? [];
  const skillsRaw = readYaml("skills.yaml") ?? [];
  const qualificationsRaw = readYaml("qualifications.yaml") ?? [];
  const publicationsRaw = readYaml("publications.yaml") ?? [];

  const projects = projectsRaw
    .filter((p) => p.featured !== false && p.active !== false)
    .map((p) => ({
      highlights: [],
      repo_url: "",
      image_alt: "",
      og_image: "",
      status: "",
      tags: [],
      featured: true,
      active: true,
      ...p,
    }));

  const skills = skillsRaw.map((s) => ({
    end_date: null,
    subskills: [],
    ...s,
    experience_label: computeExperienceLabel(s.start_date, s.end_date ?? null),
  }));

  const qualifications = qualificationsRaw
    .map((q) => ({
      end_date: null,
      description: "",
      ...q,
      years: computeYears(q.start_date, q.end_date ?? null),
    }))
    .sort((a, b) => String(b.start_date).localeCompare(String(a.start_date)));

  const educations = qualifications.filter((q) => q.qualification_type === "edu");
  const works = qualifications.filter((q) => q.qualification_type === "work");
  const publications = publicationsRaw
    .filter((pub) => pub.featured !== false)
    .map((pub) => ({
      venue: "",
      year: null,
      featured: true,
      ...pub,
    }));

  return {
    profile: {
      phone: "",
      about_paragraphs: [],
      focus_areas: [],
      about_image_url: "",
      about_image_alt: "",
      avatar_alt: "",
      stats: [],
      socials: [],
      certifications: [],
      ...profile,
    },
    projects,
    skills,
    educations,
    works,
    publications,
    config: {
      recaptcha_enabled: false,
      recaptcha_site_key: "",
    },
  };
}

function updateStaticProjectHead(templateHtml, profile, project) {
  const title = `${project.title} — ${profile.name} | ${profile.brand}`;
  const canonical = `https://acalmo.me/projects/${project.id}`;
  return templateHtml
    .replace(/<title>[\s\S]*?<\/title>/, `<title>${escapeHtmlAttr(title)}</title>`)
    .replace(
      /<link rel="canonical" href="[^"]*"\s*\/>/,
      `<link rel="canonical" href="${escapeHtmlAttr(canonical)}" />`,
    );
}

async function main() {
  const indexHtmlPath = path.join(DIST_DIR, "index.html");
  if (!fs.existsSync(indexHtmlPath)) {
    throw new Error(`Expected built HTML at ${indexHtmlPath}`);
  }

  const templateHtml = fs.readFileSync(indexHtmlPath, "utf-8");
  if (!templateHtml.includes(ROOT_PLACEHOLDER)) {
    throw new Error(`Could not find ${ROOT_PLACEHOLDER} in ${indexHtmlPath}`);
  }

  const ssrEntryUrl = pathToFileURL(path.join(SSR_DIR, "entry-server.js")).href;
  const { render } = await import(ssrEntryUrl);
  const data = loadPortfolioData();

  const homeHtml = templateHtml.replace(
    ROOT_PLACEHOLDER,
    `<div id="root">${render(data, "/")}</div>`,
  );
  fs.writeFileSync(indexHtmlPath, homeHtml, "utf-8");
  console.log("Prerendered / -> dist/index.html");

  for (const project of data.projects) {
    const projectRoute = `/projects/${project.id}`;
    const projectDir = path.join(DIST_DIR, "projects", project.id);
    fs.mkdirSync(projectDir, { recursive: true });
    const projectTemplate = updateStaticProjectHead(templateHtml, data.profile, project);
    const projectHtml = projectTemplate.replace(
      ROOT_PLACEHOLDER,
      `<div id="root">${render(data, projectRoute)}</div>`,
    );
    fs.writeFileSync(path.join(projectDir, "index.html"), projectHtml, "utf-8");
    console.log(`Prerendered ${projectRoute} -> dist/projects/${project.id}/index.html`);
  }

  fs.rmSync(SSR_DIR, { recursive: true, force: true });
  console.log("Cleaned up dist-ssr/");
}

main().catch((err) => {
  console.error("Prerender failed:", err);
  process.exitCode = 1;
});
