import json
import logging
from datetime import date

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings, get_settings
from app.core.logging import JsonFormatter
from app.main import _inject_bootstrap_data, create_app
from app.schemas.portfolio import Profile, Project, Publication, Qualification, Skill, SocialLink


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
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
        health = prod_client.get("/health")
        assert health.status_code == 200
        assert "max-age=31536000" in health.headers["strict-transport-security"]
        assert prod_client.get("/docs").status_code == 404
        assert prod_client.get("/openapi.json").status_code == 404


def test_robots_txt(client: TestClient) -> None:
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "Sitemap: https://acalmo.me/sitemap.xml" in response.text


def test_sitemap_xml(client: TestClient) -> None:
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/xml")
    assert "<loc>https://acalmo.me/</loc>" in response.text


def test_sitemap_xml_escapes_special_characters(test_settings: Settings) -> None:
    special_settings = test_settings.model_copy(update={"site_url": "https://acalmo.me/?a=1&b=2"})
    with TestClient(create_app(special_settings)) as special_client:
        response = special_client.get("/sitemap.xml")
    assert response.status_code == 200
    assert "https://acalmo.me/?a=1&amp;b=2/" in response.text


def test_portfolio_endpoint_returns_typed_data_and_cache_headers(client: TestClient) -> None:
    response = client.get("/api/v1/portfolio", headers={"Accept-Encoding": "gzip"})
    assert response.status_code == 200
    assert "max-age=300" in response.headers["cache-control"]
    assert "stale-while-revalidate=86400" in response.headers["cache-control"]
    assert response.headers.get("content-encoding") == "gzip"
    etag = response.headers["etag"]
    assert etag

    not_modified = client.get("/api/v1/portfolio", headers={"If-None-Match": etag})
    assert not_modified.status_code == 304
    assert not_modified.headers["etag"] == etag

    data = response.json()

    assert data["profile"]["name"] == "Andrés Álvarez"
    assert len(data["projects"]) >= 1
    lead_project = data["projects"][0]
    assert lead_project["id"] == "salary-calculator"
    assert lead_project["title"] == "Colombian Payroll Calculator & Shift-Cost Optimizer"
    assert lead_project["url"] == "https://salario.acalmo.me/"
    assert lead_project["repo_url"] == "https://github.com/acamalvarez/calculadora-salario"
    assert lead_project["image"] == "/img/salary_calculator.webp"
    assert "React 19" in lead_project["tags"]
    assert "Tailwind CSS v4" in lead_project["tags"]
    assert "Node.js (node:test)" in lead_project["tags"]
    assert len(lead_project["highlights"]) == 4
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

    asset = client.get("/assets/app.js")
    assert asset.status_code == 200
    assert "immutable" in asset.headers["cache-control"]

    img = client.get("/img/perfil.webp")
    assert img.status_code == 200
    assert "max-age=604800" in img.headers["cache-control"]
    assert "stale-while-revalidate=2592000" in img.headers["cache-control"]

    favicon = client.get("/favicon.ico")
    assert favicon.status_code == 200
    assert favicon.headers["cache-control"] == "public, max-age=86400"

    assert client.get("/api").status_code == 404
    assert client.get("/api/v1/does-not-exist").status_code == 404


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


def test_index_html_bootstrapped_and_unknown_paths_return_404(client: TestClient) -> None:
    index_resp = client.get("/index.html")
    assert index_resp.status_code == 200
    assert '<script id="portfolio-data" type="application/json">' in index_resp.text
    assert index_resp.headers["cache-control"] == "no-cache"

    assert client.get("/img/missing.webp").status_code == 404
    assert client.get("/nonexistent-route").status_code == 404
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
