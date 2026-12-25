from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic_settings import SettingsConfigDict

from app.config import Settings
from app.core.rate_limit import limiter
from app.main import create_app


class _TestSettings(Settings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    (dist_dir / "index.html").write_text("<!doctype html><html><body>acalmo</body></html>", encoding="utf-8")
    (dist_dir / "favicon.ico").write_bytes(b"ico")
    img_dir = dist_dir / "img"
    img_dir.mkdir()
    (img_dir / "perfil.webp").write_bytes(b"webp")
    pdf_dir = dist_dir / "pdf"
    pdf_dir.mkdir()
    (pdf_dir / "resume-acam.pdf").write_bytes(b"%PDF-1.5")
    (dist_dir / "site.webmanifest").write_text('{"name":"acalmo"}', encoding="utf-8")
    assets = dist_dir / "assets"
    assets.mkdir()
    (assets / "app.js").write_text("console.log('ok');", encoding="utf-8")

    return _TestSettings(
        environment="test",
        site_url="https://acalmo.me",
        resend_api_key="",
        contact_from_email="Acalmo Portfolio <noreply@acalmo.me>",
        contact_to_email="hi@acalmo.me",
        recaptcha_enabled=False,
        frontend_dist_dir=dist_dir,
        rate_limit_enabled=True,
    )


@pytest.fixture
def client(test_settings: Settings) -> Generator[TestClient]:
    limiter.reset()
    application = create_app(test_settings)
    with TestClient(application) as test_client:
        yield test_client
    limiter.reset()
