from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from app.schemas.portfolio import Profile, Project, Publication, Qualification, Skill


@dataclass(frozen=True)
class PortfolioContent:
    profile: Profile
    projects: list[Project]
    skills: list[Skill]
    educations: list[Qualification]
    works: list[Qualification]
    publications: list[Publication]

    def to_prompt_context(self) -> str:
        """Build a compact plain-text summary of portfolio data for the Digital Twin."""
        lines: list[str] = [
            f"Name: {self.profile.name}",
            f"Role: {self.profile.role}",
            f"Location: {self.profile.location}",
            f"Bio: {self.profile.bio}",
            "",
            "Skills:",
        ]
        for skill in self.skills:
            subs = ", ".join(skill.subskills)
            lines.append(f"- {skill.name} ({skill.experience_label}): {subs}")

        lines.append("")
        lines.append("Work Experience:")
        for work in self.works:
            lines.append(f"- {work.title} at {work.subtitle} ({work.years})")

        lines.append("")
        lines.append("Education:")
        for edu in self.educations:
            lines.append(f"- {edu.title} at {edu.subtitle} ({edu.years})")

        lines.append("")
        lines.append("Featured Projects:")
        for project in self.projects:
            tags = ", ".join(project.tags)
            repo_note = f" | Repo: {project.repo_url}" if project.repo_url and project.repo_url != project.url else ""
            lines.append(f"- {project.title} [{tags}]: {project.description} ({project.url}{repo_note})")
            for highlight in project.highlights:
                lines.append(f"  * {highlight}")

        if self.profile.certifications:
            lines.append("")
            lines.append("Certifications:")
            for cert in self.profile.certifications:
                lines.append(f"- {cert.name} ({cert.issuer})")

        if self.publications:
            lines.append("")
            lines.append("Publications:")
            for pub in self.publications:
                lines.append(f"- {pub.title} ({pub.url})")

        return "\n".join(lines)


def _read_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_portfolio_content(data_dir: Path) -> PortfolioContent:
    profile_raw = _read_yaml(data_dir / "profile.yaml") or {}
    projects_raw = _read_yaml(data_dir / "projects.yaml") or []
    skills_raw = _read_yaml(data_dir / "skills.yaml") or []
    qualifications_raw = _read_yaml(data_dir / "qualifications.yaml") or []
    publications_raw = _read_yaml(data_dir / "publications.yaml") or []

    profile = Profile.model_validate(profile_raw)
    all_projects = [Project.model_validate(item) for item in projects_raw]
    featured_projects = [p for p in all_projects if p.featured and p.active]

    skills = [Skill.model_validate(item) for item in skills_raw]

    qualifications = sorted(
        (Qualification.model_validate(item) for item in qualifications_raw),
        key=lambda q: q.start_date,
        reverse=True,
    )
    educations = [q for q in qualifications if q.qualification_type == "edu"]
    works = [q for q in qualifications if q.qualification_type == "work"]

    all_publications = [Publication.model_validate(item) for item in publications_raw]
    featured_publications = [pub for pub in all_publications if pub.featured]

    return PortfolioContent(
        profile=profile,
        projects=featured_projects,
        skills=skills,
        educations=educations,
        works=works,
        publications=featured_publications,
    )
