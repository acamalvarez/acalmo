import base64
import hashlib
import html
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.config import Settings
from app.schemas.portfolio import Project
from app.services.content import PortfolioContent

SEO_HEAD_START = "<!-- SEO_HEAD_START -->"
SEO_HEAD_END = "<!-- SEO_HEAD_END -->"

HOME_TITLE = "Andrés Álvarez | Python, Cloud & AI Engineer — acalmo"
HOME_DESCRIPTION = (
    "Andrés Álvarez — Python, FastAPI, Django & Google Cloud engineer in Medellín. "
    "Explore featured projects, publications, credentials, and AI Digital Twin."
)
DEFAULT_OG_IMAGE_PATH = "/img/og-card.png"
OG_IMAGE_WIDTH = 1200
OG_IMAGE_HEIGHT = 630
TWITTER_HANDLE = "@acamalvarez"


def canonical_origin(site_url: str) -> str:
    return site_url.rstrip("/")


def compute_data_lastmod(data_dir: Path) -> str:
    mtimes: list[float] = []
    if data_dir.is_dir():
        for yaml_file in data_dir.glob("*.yaml"):
            try:
                mtimes.append(yaml_file.stat().st_mtime)
            except OSError:
                continue
    if not mtimes:
        return datetime.now(UTC).date().isoformat()
    return datetime.fromtimestamp(max(mtimes), tz=UTC).date().isoformat()


def _normalize_etag(tag: str) -> str:
    stripped = tag.strip()
    if stripped.startswith(("W/", "w/")):
        stripped = stripped[2:].strip()
    return stripped


def if_none_match_matches(header_value: str | None, current_etag: str) -> bool:
    if not header_value:
        return False
    target = _normalize_etag(current_etag)
    for raw_candidate in header_value.split(","):
        candidate = raw_candidate.strip()
        if candidate == "*" or _normalize_etag(candidate) == target:
            return True
    return False


def safe_json_for_html(payload: str) -> str:
    return (
        payload.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def extract_inline_script_sha256(document_html: str, script_id: str = "theme-init") -> str | None:
    pattern = re.compile(
        rf'<script\b[^>]*\bid="{re.escape(script_id)}"[^>]*>(.*?)</script>',
        re.DOTALL | re.IGNORECASE,
    )
    match = pattern.search(document_html)
    if match is None:
        return None
    script_body = match.group(1)
    if not script_body:
        return None
    digest = hashlib.sha256(script_body.encode("utf-8")).digest()
    return f"sha256-{base64.b64encode(digest).decode('ascii')}"


def _extract_org_name(subtitle: str) -> str:
    for separator in ("—", "–", " - "):
        if separator in subtitle:
            return subtitle.split(separator, 1)[0].strip()
    return subtitle.strip()


def _parse_location(location: str) -> dict[str, str]:
    parts = [part.strip() for part in location.split(",") if part.strip()]
    address: dict[str, str] = {"@type": "PostalAddress"}
    if parts:
        address["addressLocality"] = parts[0]
    if len(parts) >= 2:
        country = parts[-1]
        address["addressCountry"] = "CO" if country.lower() == "colombia" else country
    return address


def _absolute_asset_url(site: str, asset_url: str) -> str:
    if asset_url.startswith(("http://", "https://")):
        return asset_url
    return f"{site}{asset_url if asset_url.startswith('/') else '/' + asset_url}"


def _truncate_description(text: str, max_len: int = 158) -> str:
    normalized = " ".join(text.split())
    if len(normalized) <= max_len:
        return normalized
    clipped = normalized[: max_len - 1].rsplit(" ", 1)[0].rstrip(".,;:-")
    return f"{clipped}…"


def _is_deployed_project(project: Project) -> bool:
    return bool(project.url and project.url != project.repo_url)


def _build_project_entity(site: str, project: Project) -> dict[str, Any]:
    page_url = f"{site}/projects/{project.id}"
    image_url = _absolute_asset_url(site, project.image)
    author_ref = {"@id": f"{site}/#person"}

    if _is_deployed_project(project):
        entity: dict[str, Any] = {
            "@type": "SoftwareApplication",
            "@id": f"{page_url}#project",
            "name": project.title,
            "description": project.description,
            "url": project.url,
            "mainEntityOfPage": page_url,
            "applicationCategory": "WebApplication",
            "operatingSystem": "Any",
            "image": image_url,
            "author": author_ref,
            "offers": {
                "@type": "Offer",
                "price": "0",
                "priceCurrency": "USD",
            },
        }
        if project.repo_url:
            entity["codeRepository"] = project.repo_url
        if project.highlights:
            entity["featureList"] = project.highlights
        if project.tags:
            entity["keywords"] = ", ".join(project.tags)
        return entity

    repo_url = project.repo_url or project.url
    code_entity: dict[str, Any] = {
        "@type": "SoftwareSourceCode",
        "@id": f"{page_url}#project",
        "name": project.title,
        "description": project.description,
        "url": page_url,
        "codeRepository": repo_url,
        "image": image_url,
        "author": author_ref,
    }
    if project.tags:
        code_entity["programmingLanguage"] = project.tags
        code_entity["keywords"] = ", ".join(project.tags)
    return code_entity


def build_home_json_ld(content: PortfolioContent, settings: Settings, lastmod: str) -> dict[str, Any]:
    site = canonical_origin(settings.site_url)
    profile = content.profile

    knows_about: list[str] = []
    seen_topics: set[str] = set()
    for skill in content.skills:
        for candidate in [skill.name, *skill.subskills]:
            key = candidate.casefold()
            if key not in seen_topics:
                seen_topics.add(key)
                knows_about.append(candidate)

    active_work = next((w for w in content.works if w.end_date is None), content.works[0] if content.works else None)
    job_title = active_work.title if active_work else profile.role

    person: dict[str, Any] = {
        "@type": "Person",
        "@id": f"{site}/#person",
        "name": profile.name,
        "alternateName": [profile.short_name, profile.brand],
        "url": f"{site}/",
        "image": _absolute_asset_url(site, profile.avatar_url),
        "jobTitle": job_title,
        "description": profile.bio,
        "address": _parse_location(profile.location),
    }
    if profile.socials:
        person["sameAs"] = [social.url for social in profile.socials]
    if knows_about:
        person["knowsAbout"] = knows_about
    if active_work:
        org_name = _extract_org_name(active_work.subtitle)
        if org_name:
            person["worksFor"] = {"@type": "Organization", "name": org_name}

    alumni_seen: set[str] = set()
    alumni: list[dict[str, str]] = []
    for edu in content.educations:
        school_name = _extract_org_name(edu.subtitle)
        key = school_name.casefold()
        if school_name and key not in alumni_seen:
            alumni_seen.add(key)
            alumni.append({"@type": "CollegeOrUniversity", "name": school_name})
    if alumni:
        person["alumniOf"] = alumni

    if profile.certifications:
        person["hasCredential"] = [
            {
                "@type": "EducationalOccupationalCredential",
                "name": cert.name,
                "credentialCategory": "certification",
                "url": cert.url,
                "recognizedBy": {"@type": "Organization", "name": cert.issuer},
            }
            for cert in profile.certifications
        ]

    graph: list[dict[str, Any]] = [
        {
            "@type": "WebSite",
            "@id": f"{site}/#website",
            "url": f"{site}/",
            "name": profile.brand,
            "inLanguage": "en",
            "author": {"@id": f"{site}/#person"},
        },
        {
            "@type": "ProfilePage",
            "@id": f"{site}/#webpage",
            "url": f"{site}/",
            "name": HOME_TITLE,
            "description": HOME_DESCRIPTION,
            "dateModified": lastmod,
            "isPartOf": {"@id": f"{site}/#website"},
            "mainEntity": {"@id": f"{site}/#person"},
            "inLanguage": "en",
        },
        person,
    ]

    if content.projects:
        graph.append(
            {
                "@type": "ItemList",
                "@id": f"{site}/#projects",
                "name": "Featured Projects",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": index,
                        "url": f"{site}/projects/{project.id}",
                        "item": _build_project_entity(site, project),
                    }
                    for index, project in enumerate(content.projects, start=1)
                ],
            }
        )

    for pub in content.publications:
        article: dict[str, Any] = {
            "@type": "ScholarlyArticle",
            "@id": f"{site}/#publication-{pub.id}",
            "headline": pub.title,
            "url": pub.url,
            "sameAs": pub.url,
            "author": {"@id": f"{site}/#person"},
        }
        if pub.year is not None:
            article["datePublished"] = str(pub.year)
        if pub.venue:
            article["isPartOf"] = {"@type": "Periodical", "name": pub.venue}
        graph.append(article)

    return {"@context": "https://schema.org", "@graph": graph}


def build_project_json_ld(
    content: PortfolioContent,
    project: Project,
    settings: Settings,
    lastmod: str,
) -> dict[str, Any]:
    site = canonical_origin(settings.site_url)
    profile = content.profile
    page_url = f"{site}/projects/{project.id}"
    description = _truncate_description(project.description)

    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{site}/#website",
                "url": f"{site}/",
                "name": profile.brand,
                "inLanguage": "en",
                "author": {"@id": f"{site}/#person"},
            },
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": f"{project.title} — {profile.name} | {profile.brand}",
                "description": description,
                "dateModified": lastmod,
                "isPartOf": {"@id": f"{site}/#website"},
                "breadcrumb": {"@id": f"{page_url}#breadcrumb"},
                "mainEntity": {"@id": f"{page_url}#project"},
                "inLanguage": "en",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{page_url}#breadcrumb",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Home",
                        "item": f"{site}/",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": "Projects",
                        "item": f"{site}/#projects",
                    },
                    {
                        "@type": "ListItem",
                        "position": 3,
                        "name": project.title,
                        "item": page_url,
                    },
                ],
            },
            {
                "@type": "Person",
                "@id": f"{site}/#person",
                "name": profile.name,
                "url": f"{site}/",
            },
            _build_project_entity(site, project),
        ],
    }


def build_seo_head_markup(
    *,
    title: str,
    description: str,
    canonical_url: str,
    og_type: str,
    og_image_url: str,
    og_image_alt: str,
    og_image_width: int,
    og_image_height: int,
    json_ld: dict[str, Any],
    is_production: bool,
    site_name: str,
    author: str,
    twitter_handle: str = TWITTER_HANDLE,
) -> str:
    def esc(value: str) -> str:
        return html.escape(value, quote=True)

    robots_content = "index, follow, max-image-preview:large, max-snippet:-1" if is_production else "noindex, nofollow"
    ld_json = safe_json_for_html(json.dumps(json_ld, ensure_ascii=False))

    lines = [
        f"    <title>{html.escape(title)}</title>",
        f'    <meta name="description" content="{esc(description)}" />',
        f'    <meta name="author" content="{esc(author)}" />',
        f'    <meta name="robots" content="{robots_content}" />',
        f'    <link rel="canonical" href="{esc(canonical_url)}" />',
        f'    <meta property="og:type" content="{esc(og_type)}" />',
        f'    <meta property="og:site_name" content="{esc(site_name)}" />',
        '    <meta property="og:locale" content="en_US" />',
        f'    <meta property="og:title" content="{esc(title)}" />',
        f'    <meta property="og:description" content="{esc(description)}" />',
        f'    <meta property="og:url" content="{esc(canonical_url)}" />',
        f'    <meta property="og:image" content="{esc(og_image_url)}" />',
        f'    <meta property="og:image:width" content="{og_image_width}" />',
        f'    <meta property="og:image:height" content="{og_image_height}" />',
        f'    <meta property="og:image:alt" content="{esc(og_image_alt)}" />',
        '    <meta name="twitter:card" content="summary_large_image" />',
        f'    <meta name="twitter:title" content="{esc(title)}" />',
        f'    <meta name="twitter:description" content="{esc(description)}" />',
        f'    <meta name="twitter:image" content="{esc(og_image_url)}" />',
        f'    <meta name="twitter:image:alt" content="{esc(og_image_alt)}" />',
        f'    <meta name="twitter:creator" content="{esc(twitter_handle)}" />',
        f'    <meta name="twitter:site" content="{esc(twitter_handle)}" />',
        f'    <script type="application/ld+json">{ld_json}</script>',
    ]
    return "\n".join(lines)


def build_home_seo_head(
    content: PortfolioContent,
    settings: Settings,
    lastmod: str,
    *,
    is_production: bool,
) -> str:
    site = canonical_origin(settings.site_url)
    og_image_url = _absolute_asset_url(site, DEFAULT_OG_IMAGE_PATH)
    json_ld = build_home_json_ld(content, settings, lastmod)
    return build_seo_head_markup(
        title=HOME_TITLE,
        description=HOME_DESCRIPTION,
        canonical_url=f"{site}/",
        og_type="profile",
        og_image_url=og_image_url,
        og_image_alt=f"{content.profile.name} — {content.profile.role} portfolio preview card",
        og_image_width=OG_IMAGE_WIDTH,
        og_image_height=OG_IMAGE_HEIGHT,
        json_ld=json_ld,
        is_production=is_production,
        site_name=content.profile.brand,
        author=content.profile.name,
    )


def build_project_seo_head(
    content: PortfolioContent,
    project: Project,
    settings: Settings,
    lastmod: str,
    *,
    is_production: bool,
) -> str:
    site = canonical_origin(settings.site_url)
    profile = content.profile
    og_path = project.og_image or DEFAULT_OG_IMAGE_PATH
    og_image_url = _absolute_asset_url(site, og_path)
    json_ld = build_project_json_ld(content, project, settings, lastmod)
    return build_seo_head_markup(
        title=f"{project.title} — {profile.name} | {profile.brand}",
        description=_truncate_description(project.description),
        canonical_url=f"{site}/projects/{project.id}",
        og_type="article",
        og_image_url=og_image_url,
        og_image_alt=project.image_alt or f"{project.title} preview card",
        og_image_width=OG_IMAGE_WIDTH,
        og_image_height=OG_IMAGE_HEIGHT,
        json_ld=json_ld,
        is_production=is_production,
        site_name=profile.brand,
        author=profile.name,
    )


def inject_seo_head(template_html: str, seo_head_markup: str) -> str:
    start_idx = template_html.find(SEO_HEAD_START)
    end_idx = template_html.find(SEO_HEAD_END)
    if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
        end_idx += len(SEO_HEAD_END)
        replacement = f"{SEO_HEAD_START}\n{seo_head_markup}\n    {SEO_HEAD_END}"
        return f"{template_html[:start_idx]}{replacement}{template_html[end_idx:]}"
    if "</head>" in template_html:
        return template_html.replace("</head>", f"{seo_head_markup}\n</head>", 1)
    return template_html


def inject_bootstrap_script(document_html: str, payload_json: str) -> str:
    safe_json = safe_json_for_html(payload_json)
    script_tag = f'<script id="portfolio-data" type="application/json">{safe_json}</script>'
    if "</body>" in document_html:
        return document_html.replace("</body>", f"{script_tag}</body>", 1)
    return f"{document_html}{script_tag}"


def render_html_page(template_html: str, seo_head_markup: str, portfolio_json: str) -> tuple[bytes, str]:
    with_head = inject_seo_head(template_html, seo_head_markup)
    hydrated = inject_bootstrap_script(with_head, portfolio_json)
    rendered_bytes = hydrated.encode("utf-8")
    etag = f'"{hashlib.sha256(rendered_bytes).hexdigest()[:16]}"'
    return rendered_bytes, etag


def render_llms_txt(content: PortfolioContent, settings: Settings) -> str:
    site = canonical_origin(settings.site_url)
    profile = content.profile
    lines: list[str] = [
        f"# {profile.name} ({profile.brand})",
        "",
        f"> {profile.role} based in {profile.location}. {profile.bio}",
        "",
        "## Key Pages",
        f"- [Portfolio Home]({site}/): Overview, technical stack, experience, education, "
        "certifications, publications, and AI Digital Twin.",
    ]
    for project in content.projects:
        lines.append(f"- [{project.title}]({site}/projects/{project.id}): {project.description}")
    lines.append(f"- [Sitemap]({site}/sitemap.xml): XML sitemap of canonical URLs.")

    extra_about = [p for p in profile.about_paragraphs if p.strip() and p.strip() != profile.bio.strip()]
    if extra_about:
        lines.extend(["", "## About"])
        for paragraph in extra_about:
            lines.append(paragraph)
        if profile.focus_areas:
            lines.append("")
            for area in profile.focus_areas:
                lines.append(f"- **{area.title}**: {area.description}")

    if content.skills:
        lines.extend(["", "## Skills"])
        for skill in content.skills:
            subs = ", ".join(skill.subskills)
            lines.append(f"- **{skill.name}** ({skill.experience_label}): {subs}")

    if content.projects:
        lines.extend(["", "## Featured Projects"])
        for project in content.projects:
            status_suffix = f" [{project.status}]" if project.status else ""
            lines.append(f"### {project.title}{status_suffix}")
            lines.append(project.description)
            lines.append(f"- Case Study: {site}/projects/{project.id}")
            if _is_deployed_project(project):
                lines.append(f"- Live App: {project.url}")
            if project.repo_url:
                lines.append(f"- Repository: {project.repo_url}")
            if project.tags:
                lines.append(f"- Tech Stack: {', '.join(project.tags)}")
            for highlight in project.highlights:
                lines.append(f"  - {highlight}")
            lines.append("")

    if content.works:
        lines.extend(["## Work Experience"])
        for work in content.works:
            desc = f" — {work.description}" if work.description else ""
            lines.append(f"- **{work.title}**, {work.subtitle} ({work.years}){desc}")

    if content.educations:
        lines.extend(["", "## Education"])
        for edu in content.educations:
            desc = f" — {edu.description}" if edu.description else ""
            lines.append(f"- **{edu.title}**, {edu.subtitle} ({edu.years}){desc}")

    if profile.certifications:
        lines.extend(["", "## Certifications"])
        for cert in profile.certifications:
            lines.append(f"- [{cert.name}]({cert.url}) — {cert.issuer}")

    if content.publications:
        lines.extend(["", "## Publications"])
        for pub in content.publications:
            meta_parts = [p for p in (pub.venue, str(pub.year) if pub.year else "") if p]
            meta = f" ({', '.join(meta_parts)})" if meta_parts else ""
            lines.append(f"- [{pub.title}]({pub.url}){meta}")

    lines.extend(["", "## Contact & Profiles", f"- Email: {profile.email}"])
    for social in profile.socials:
        lines.append(f"- [{social.name}]({social.url})")

    return "\n".join(lines).rstrip() + "\n"


def render_not_found_html(brand: str = "acalmo") -> bytes:
    safe_brand = html.escape(brand)
    doc = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Page Not Found — {safe_brand}</title>
    <meta name="robots" content="noindex, nofollow" />
    <style>
      :root {{
        color-scheme: light dark;
        --bg: #f8fafc;
        --card: #ffffff;
        --border: #e2e8f0;
        --text: #0f172a;
        --muted: #475569;
        --accent: #0d9488;
        --accent-hover: #0f766e;
      }}
      @media (prefers-color-scheme: dark) {{
        :root {{
          --bg: #090d16;
          --card: #0f172a;
          --border: #1e293b;
          --text: #f8fafc;
          --muted: #94a3b8;
          --accent: #14b8a6;
          --accent-hover: #2dd4bf;
        }}
      }}
      * {{ box-sizing: border-box; }}
      body {{
        margin: 0;
        min-height: 100vh;
        display: grid;
        place-items: center;
        padding: 1.5rem;
        font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
        background: var(--bg);
        color: var(--text);
      }}
      main {{
        max-width: 28rem;
        width: 100%;
        text-align: center;
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 1rem;
        padding: 2.5rem 2rem;
      }}
      .code {{
        margin: 0;
        font-family: ui-monospace, SFMono-Regular, monospace;
        font-size: 0.875rem;
        font-weight: 700;
        letter-spacing: 0.1em;
        color: var(--accent);
      }}
      h1 {{ margin: 0.75rem 0 0; font-size: 1.75rem; }}
      p {{ margin: 0.75rem 0 1.75rem; line-height: 1.6; color: var(--muted); }}
      a {{
        display: inline-block;
        background: var(--accent);
        color: #ffffff;
        text-decoration: none;
        font-weight: 600;
        font-size: 0.875rem;
        padding: 0.75rem 1.25rem;
        border-radius: 0.75rem;
      }}
      a:hover {{ background: var(--accent-hover); }}
    </style>
  </head>
  <body>
    <main>
      <p class="code">ERROR 404</p>
      <h1>Page not found</h1>
      <p>The page you&apos;re looking for doesn&apos;t exist or has been moved.</p>
      <a href="/">Back to Portfolio</a>
    </main>
  </body>
</html>
"""
    return doc.encode("utf-8")
