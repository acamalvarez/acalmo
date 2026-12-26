import base64
import hashlib
import json
import logging
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings, get_settings
from app.core.logging import JsonFormatter
from app.main import _inject_bootstrap_data, create_app
from app.schemas.portfolio import Profile, Project, Publication, Qualification, Skill, SocialLink


def _extract_json_ld(html_text: str) -> dict[str, object]:
    marker = '<script type="application/ld+json">'
    start = html_text.index(marker) + len(marker)
    end = html_text.index("</script>", start)
    return json.loads(html_text[start:end])  # type: ignore[no-any-return]


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-robots-tag"] == "noindex, nofollow"
    assert "permissions-policy" in response.headers
    csp = response.headers["content-security-policy"]
    assert "font-src 'self'" in csp
    assert "script-src 'self' https://www.google.com https://www.gstatic.com;" in csp
    assert "form-action 'self'" in csp
    assert "fonts.googleapis.com" not in csp
    assert "fonts.gstatic.com" not in csp


def test_production_disables_openapi_docs_and_sets_hsts(test_settings: Settings) -> None:
    prod_settings = test_settings.model_copy(update={"environment": "production"})
    with TestClient(create_app(prod_settings)) as prod_client:
        health = prod_client.get("/health", headers={"Host": "acalmo.me"})
        assert health.status_code == 200
        assert "max-age=31536000" in health.headers["strict-transport-security"]
        assert health.headers["x-robots-tag"] == "noindex, nofollow"
        assert prod_client.get("/docs").status_code == 404
        assert prod_client.get("/openapi.json").status_code == 404


def test_robots_txt(client: TestClient) -> None:
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "Allow: /" in response.text
    assert "Disallow: /api/" in response.text
    assert "Disallow: /pdf" not in response.text
    assert "Sitemap: https://acalmo.me/sitemap.xml" in response.text
    assert response.headers["cache-control"] == "public, max-age=3600"


def test_sitemap_xml(client: TestClient) -> None:
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/xml")
    assert response.headers["cache-control"] == "public, max-age=3600"
    assert "<loc>https://acalmo.me/</loc>" in response.text
    assert "<loc>https://acalmo.me/projects/concept-cartographer</loc>" in response.text
    assert "<loc>https://acalmo.me/projects/salary-calculator</loc>" in response.text
    assert "<loc>https://acalmo.me/projects/lunarlab</loc>" in response.text
    assert "dj4e-project" not in response.text
    assert "<lastmod>" in response.text
    assert "<changefreq>" not in response.text
    assert "<priority>" not in response.text


def test_sitemap_xml_escapes_special_characters(test_settings: Settings) -> None:
    special_settings = test_settings.model_copy(update={"site_url": "https://acalmo.me/?a=1&b=2"})
    with TestClient(create_app(special_settings)) as special_client:
        response = special_client.get("/sitemap.xml")
    assert response.status_code == 200
    assert "https://acalmo.me/?a=1&amp;b=2/" in response.text


def test_llms_txt_exposes_structured_markdown_summary(client: TestClient) -> None:
    response = client.get("/llms.txt")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["cache-control"] == "public, max-age=3600"
    assert "# Andrés Álvarez (acalmo)" in response.text
    assert "## About" in response.text
    assert "Backend & API Architecture" in response.text
    assert "https://acalmo.me/projects/concept-cartographer" in response.text
    assert "https://carto.acalmo.me/" in response.text
    assert "https://github.com/acamalvarez/concept-cartographer-web" in response.text
    assert "https://acalmo.me/projects/salary-calculator" in response.text
    assert "https://salario.acalmo.me/" in response.text
    assert "https://github.com/acamalvarez/lunarlab" in response.text
    assert "https://doi.org/10.1016/j.cattod.2018.01.025" in response.text
    assert "dj4e-project" not in response.text


def test_portfolio_endpoint_returns_typed_data_and_cache_headers(client: TestClient) -> None:
    response = client.get("/api/v1/portfolio", headers={"Accept-Encoding": "gzip"})
    assert response.status_code == 200
    assert "max-age=300" in response.headers["cache-control"]
    assert "stale-while-revalidate=86400" in response.headers["cache-control"]
    assert response.headers.get("content-encoding") == "gzip"
    assert response.headers["x-robots-tag"] == "noindex, nofollow"
    etag = response.headers["etag"]
    assert etag

    not_modified = client.get("/api/v1/portfolio", headers={"If-None-Match": etag})
    assert not_modified.status_code == 304
    assert not_modified.headers["etag"] == etag

    data = response.json()

    assert data["profile"]["name"] == "Andrés Álvarez"
    assert data["profile"]["avatar_url"] == "/img/about.webp"
    assert data["profile"]["about_image_url"] == ""
    assert len(data["profile"]["about_paragraphs"]) >= 2
    assert len(data["profile"]["focus_areas"]) == 3
    assert len(data["projects"]) == 3
    project_ids = [p["id"] for p in data["projects"]]
    assert "dj4e-project" not in project_ids

    carto = data["projects"][0]
    assert carto["id"] == "concept-cartographer"
    assert carto["title"] == "Concept Cartographer"
    assert carto["url"] == "https://carto.acalmo.me/"
    assert carto["repo_url"] == "https://github.com/acamalvarez/concept-cartographer-web"
    assert carto["image"] == "/img/concept_cartographer.webp"
    assert carto["status"] == "Live Web App"
    assert "Three.js" in carto["tags"]
    assert "FastAPI" in carto["tags"]
    assert "fastembed (ONNX)" in carto["tags"]
    assert "ripser (TDA)" in carto["tags"]
    assert "Cloud Run" in carto["tags"]
    assert len(carto["highlights"]) == 6

    lead_project = data["projects"][1]
    assert lead_project["id"] == "salary-calculator"
    assert lead_project["title"] == "Colombian Payroll Calculator & Shift-Cost Optimizer"
    assert lead_project["url"] == "https://salario.acalmo.me/"
    assert lead_project["repo_url"] == "https://github.com/acamalvarez/calculadora-salario"
    assert lead_project["image"] == "/img/salary_calculator.webp"
    assert lead_project["status"] == "Live Web App"
    assert "React 19" in lead_project["tags"]
    assert "Tailwind CSS v4" in lead_project["tags"]
    assert "Node.js (node:test)" in lead_project["tags"]
    assert len(lead_project["highlights"]) == 4

    lunarlab = data["projects"][2]
    assert lunarlab["id"] == "lunarlab"
    assert lunarlab["url"] == "https://github.com/acamalvarez/lunarlab"
    assert lunarlab["repo_url"] == "https://github.com/acamalvarez/lunarlab"
    assert lunarlab["status"] == "Open Source"

    assert len(data["skills"]) >= 1
    assert "experience_label" in data["skills"][0]
    assert len(data["works"]) >= 1
    assert "years" in data["works"][0]
    assert data["config"]["recaptcha_enabled"] is False


def test_spa_fallback_bootstraps_portfolio_and_sets_cache_headers(client: TestClient) -> None:
    root = client.get("/")
    assert root.status_code == 200
    assert "acalmo" in root.text
    assert '<script id="portfolio-data" type="application/json">' in root.text
    assert "Andrés Álvarez" in root.text
    assert root.headers["cache-control"] == "no-cache"
    etag = root.headers["etag"]
    assert etag
    assert client.get("/", headers={"If-None-Match": etag}).status_code == 304

    asset = client.get("/assets/app.js")
    assert asset.status_code == 200
    assert "immutable" in asset.headers["cache-control"]

    img = client.get("/img/about.webp")
    assert img.status_code == 200
    assert "max-age=604800" in img.headers["cache-control"]
    assert "stale-while-revalidate=2592000" in img.headers["cache-control"]

    manifest = client.get("/site.webmanifest")
    assert manifest.status_code == 200
    assert manifest.headers["content-type"].startswith("application/manifest+json")

    favicon = client.get("/favicon.ico")
    assert favicon.status_code == 200
    assert favicon.headers["cache-control"] == "public, max-age=86400"

    assert client.get("/api").status_code == 404
    assert client.get("/api/v1/does-not-exist").status_code == 404


def test_production_host_canonicalization_pdf_noindex_and_json_ld(test_settings: Settings) -> None:
    dist_dir = Path(test_settings.frontend_dist_dir)
    theme_script = '(function(){console.log("theme");})();'
    expected_hash = base64.b64encode(hashlib.sha256(theme_script.encode("utf-8")).digest()).decode("ascii")
    (dist_dir / "index.html").write_text(
        f"<!doctype html><html><head><!-- SEO_HEAD_START --><title>old</title><!-- SEO_HEAD_END -->"
        f'<script id="theme-init">{theme_script}</script></head><body><div id="root">home</div></body></html>',
        encoding="utf-8",
    )
    proj_dir = dist_dir / "projects" / "salary-calculator"
    proj_dir.mkdir(parents=True)
    (proj_dir / "index.html").write_text(
        "<!doctype html><html><head><!-- SEO_HEAD_START --><title>old</title><!-- SEO_HEAD_END -->"
        '</head><body><div id="root">case-study</div></body></html>',
        encoding="utf-8",
    )

    prod_settings = test_settings.model_copy(update={"environment": "production"})
    with TestClient(create_app(prod_settings)) as prod_client:
        # Canonical host: indexable HTML, CSP SHA-256 hash matches inline theme script
        home = prod_client.get("/", headers={"Host": "acalmo.me"})
        assert home.status_code == 200
        assert "x-robots-tag" not in home.headers
        assert f"'sha256-{expected_hash}'" in home.headers["content-security-policy"]
        assert 'content="index, follow, max-image-preview:large, max-snippet:-1"' in home.text
        assert '<link rel="canonical" href="https://acalmo.me/" />' in home.text
        assert 'property="og:image" content="https://acalmo.me/img/og-card.png"' in home.text

        home_ld = _extract_json_ld(home.text)
        graph = home_ld["@graph"]
        assert isinstance(graph, list)
        types = {node["@type"] for node in graph}
        assert {"WebSite", "ProfilePage", "Person", "ItemList", "ScholarlyArticle"}.issubset(types)
        person = next(node for node in graph if node["@type"] == "Person")
        assert person["image"] == "https://acalmo.me/img/about.webp"
        assert person["worksFor"]["name"] == "Globant"
        assert len(person["alumniOf"]) >= 1
        assert len(person["hasCredential"]) == 3
        assert "FastAPI" in person["knowsAbout"]

        # Non-canonical Cloud Run host: noindex header emitted
        run_app = prod_client.get("/", headers={"Host": "acalmo-web-service-xyz-uc.a.run.app"})
        assert run_app.status_code == 200
        assert run_app.headers["x-robots-tag"] == "noindex, nofollow"

        # www. host redirects 301 to canonical apex host (and normalizes //evil paths)
        www_redirect = prod_client.get(
            "/projects/salary-calculator?ref=nav",
            headers={"Host": "www.acalmo.me"},
            follow_redirects=False,
        )
        assert www_redirect.status_code == 301
        assert www_redirect.headers["location"] == "https://acalmo.me/projects/salary-calculator?ref=nav"

        www_slash = prod_client.get(
            "http://www.acalmo.me//evil.example/path",
            headers={"Host": "www.acalmo.me"},
            follow_redirects=False,
        )
        assert www_slash.status_code == 301
        assert www_slash.headers["location"] == "https://acalmo.me/evil.example/path"

        # PDF must always carry X-Robots-Tag: noindex, nofollow even on canonical production host
        pdf = prod_client.get("/pdf/resume-acam.pdf", headers={"Host": "acalmo.me"})
        assert pdf.status_code == 200
        assert pdf.headers["x-robots-tag"] == "noindex, nofollow"

        # Deployed project case study page + trailing slash redirect + ETag/304
        slash_redir = prod_client.get(
            "/projects/salary-calculator/",
            headers={"Host": "acalmo.me"},
            follow_redirects=False,
        )
        assert slash_redir.status_code == 301
        assert slash_redir.headers["location"] == "/projects/salary-calculator"

        salary_page = prod_client.get("/projects/salary-calculator", headers={"Host": "acalmo.me"})
        assert salary_page.status_code == 200
        assert "case-study" in salary_page.text
        assert '<link rel="canonical" href="https://acalmo.me/projects/salary-calculator" />' in salary_page.text
        assert (
            prod_client.get(
                "/projects/salary-calculator",
                headers={"Host": "acalmo.me", "If-None-Match": salary_page.headers["etag"]},
            ).status_code
            == 304
        )
        salary_ld = _extract_json_ld(salary_page.text)
        salary_types = {node["@type"] for node in salary_ld["@graph"]}  # type: ignore[attr-defined]
        assert {"WebPage", "BreadcrumbList", "SoftwareApplication"}.issubset(salary_types)

        # Undeployed open-source project uses SoftwareSourceCode schema
        lunar_page = prod_client.get("/projects/lunarlab", headers={"Host": "acalmo.me"})
        assert lunar_page.status_code == 200
        lunar_ld = _extract_json_ld(lunar_page.text)
        lunar_types = {node["@type"] for node in lunar_ld["@graph"]}  # type: ignore[attr-defined]
        assert "SoftwareSourceCode" in lunar_types


def test_schema_rejects_non_http_urls() -> None:
    with pytest.raises(ValidationError):
        SocialLink(name="Bad", url="javascript:alert(1)", icon="github")
    with pytest.raises(ValidationError):
        Project(
            id="p1",
            title="Bad",
            description="desc",
            url="ftp://example.com",
            image="/img/x.webp",
        )
    with pytest.raises(ValidationError):
        Project(
            id="p1b",
            title="Bad OG",
            description="desc",
            url="https://example.com",
            image="/img/x.webp",
            og_image="//evil.example/og.png",
        )
    with pytest.raises(ValidationError):
        Publication(id="pub1", title="Bad", url="data:text/html,hi")
    with pytest.raises(ValidationError):
        Project(
            id="p2",
            title="Bad Img",
            description="desc",
            url="https://example.com",
            image="javascript:alert(1)",
        )
    with pytest.raises(ValidationError):
        Profile(
            name="A",
            short_name="A",
            brand="a",
            role="Dev",
            tagline="tag",
            bio="bio",
            location="CO",
            email="not-an-email",
            resume_url="/pdf/cv.pdf",
            about_image_url="/img/a.webp",
            avatar_url="/img/b.webp",
        )
    with pytest.raises(ValidationError):
        Profile(
            name="A",
            short_name="A",
            brand="a",
            role="Dev",
            tagline="tag",
            bio="bio",
            location="CO",
            email="a@example.com",
            resume_url="//evil.example/cv.pdf",
            about_image_url="/img/a.webp",
            avatar_url="/img/b.webp",
        )
    with pytest.raises(ValidationError):
        Profile(
            name="A",
            short_name="A",
            brand="a",
            role="Dev",
            tagline="tag",
            bio="bio",
            location="CO",
            email="a@example.com",
            resume_url="/pdf/cv.pdf",
            about_image_url="//evil.example/a.webp",
            avatar_url="/img/b.webp",
        )
    empty_about_profile = Profile(
        name="A",
        short_name="A",
        brand="a",
        role="Dev",
        tagline="tag",
        bio="bio",
        location="CO",
        email="a@example.com",
        resume_url="/pdf/cv.pdf",
        about_image_url="",
        avatar_url="/img/about.webp",
    )
    assert empty_about_profile.about_image_url == ""


def test_json_formatter_preserves_reserved_log_fields() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="app.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Original message",
        args=(),
        exc_info=None,
    )
    record.structured = {
        "severity": "CRITICAL",
        "message": "Overwritten",
        "logger": "spoofed",
        "event": "safe_event",
    }
    parsed = json.loads(formatter.format(record))
    assert parsed["severity"] == "INFO"
    assert parsed["message"] == "Original message"
    assert parsed["logger"] == "app.test"
    assert parsed["event"] == "safe_event"


def test_skill_and_qualification_computed_fields() -> None:
    skill = Skill(id="py", name="Python", start_date=date(2020, 1, 1), end_date=date(2025, 1, 1))
    assert skill.experience_label == "More than 5 years"

    short_skill = Skill(id="new", name="Rust", start_date=date.today())
    assert short_skill.experience_label == "More than 1 year"

    current_work = Qualification(
        id="w1",
        qualification_type="work",
        title="Engineer",
        subtitle="Acme",
        start_date=date(2022, 1, 1),
        end_date=None,
    )
    assert current_work.years == "2022 - Present"

    past_edu = Qualification(
        id="e1",
        qualification_type="edu",
        title="BSc",
        subtitle="Uni",
        start_date=date(2016, 1, 1),
        end_date=date(2020, 6, 1),
    )
    assert past_edu.years == "2016 - 2020"


def test_bootstrap_json_escapes_html_breaking_sequences() -> None:
    payload = json.dumps({"note": "<!-- <script>alert(1)</script> & \u2028\u2029"})
    html = _inject_bootstrap_data("<html><body>app</body></html>", payload).decode("utf-8")
    start_marker = '<script id="portfolio-data" type="application/json">'
    start = html.index(start_marker) + len(start_marker)
    end = html.index("</script></body>")
    embedded = html[start:end]
    assert "<" not in embedded
    assert ">" not in embedded
    assert "&" not in embedded
    assert json.loads(embedded) == {"note": "<!-- <script>alert(1)</script> & \u2028\u2029"}


def test_assets_404_not_cached_as_immutable(client: TestClient) -> None:
    missing_asset = client.get("/assets/does-not-exist.js")
    assert missing_asset.status_code == 404
    assert "immutable" not in missing_asset.headers.get("cache-control", "")


def test_index_html_redirects_to_root_and_unknown_paths_return_404(client: TestClient) -> None:
    redirect_resp = client.get("/index.html", follow_redirects=False)
    assert redirect_resp.status_code == 301
    assert redirect_resp.headers["location"] == "/"

    followed = client.get("/index.html", follow_redirects=True)
    assert followed.status_code == 200
    assert '<script id="portfolio-data" type="application/json">' in followed.text
    assert followed.headers["cache-control"] == "no-cache"

    missing_img = client.get("/img/missing.webp")
    assert missing_img.status_code == 404
    assert missing_img.headers["content-type"].startswith("application/json")

    missing_page_json = client.get("/nonexistent-route", headers={"Accept": "application/json"})
    assert missing_page_json.status_code == 404
    assert missing_page_json.headers["content-type"].startswith("application/json")

    missing_page_html = client.get("/nonexistent-route", headers={"Accept": "text/html"})
    assert missing_page_html.status_code == 404
    assert missing_page_html.headers["content-type"].startswith("text/html")
    assert missing_page_html.headers["x-robots-tag"] == "noindex, nofollow"
    assert 'href="/"' in missing_page_html.text

    assert client.get("/%00bad").status_code == 404


def test_portfolio_if_none_match_handles_weak_list_and_wildcard(client: TestClient) -> None:
    initial = client.get("/api/v1/portfolio")
    assert initial.status_code == 200
    etag = initial.headers["etag"]

    assert client.get("/api/v1/portfolio", headers={"If-None-Match": f"W/{etag}"}).status_code == 304
    assert client.get("/api/v1/portfolio", headers={"If-None-Match": f'"stale", {etag}'}).status_code == 304
    assert client.get("/api/v1/portfolio", headers={"If-None-Match": "*"}).status_code == 304


def test_portfolio_respects_settings_dependency_override(test_settings: Settings) -> None:
    application = create_app(test_settings)
    overridden = test_settings.model_copy(update={"recaptcha_enabled": True, "recaptcha_site_key": "override-site-key"})
    application.dependency_overrides[get_settings] = lambda: overridden

    with TestClient(application) as override_client:
        response = override_client.get("/api/v1/portfolio")
    assert response.status_code == 200
    assert response.json()["config"] == {
        "recaptcha_enabled": True,
        "recaptcha_site_key": "override-site-key",
    }
