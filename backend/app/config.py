import functools
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")

    environment: str = "development"
    site_url: str = "https://acalmo.me"
    cors_origins: str | list[str] = ""
    trusted_proxy_count: int = Field(default=1, ge=0)
    max_request_body_bytes: int = Field(default=65536, ge=1024)

    # Contact form (Resend)
    resend_api_key: str = ""
    contact_from_email: str = "Acalmo Portfolio <noreply@acalmo.me>"
    contact_to_email: str = "hi@acalmo.me"

    # Google reCAPTCHA v3
    recaptcha_enabled: bool = False
    recaptcha_site_key: str = ""
    recaptcha_secret_key: str = ""
    recaptcha_required_score: float = 0.5
    recaptcha_allowed_hostnames: str | list[str] = ""

    # Digital Twin (Vertex AI / Google GenAI)
    google_cloud_project: str = ""
    google_cloud_location: str = "global"
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_max_output_tokens: int = Field(default=1024, ge=64, le=4096)
    gemini_thinking_level: Literal["MINIMAL", "LOW", "MEDIUM", "HIGH"] = "MINIMAL"
    gemini_init_timeout_seconds: float = Field(default=15.0, gt=0.0, le=60.0)
    gemini_stream_timeout_seconds: float = Field(default=30.0, gt=0.0, le=120.0)
    twin_instructions: str = ""

    # Paths & flags
    data_dir: Path = PROJECT_ROOT / "backend" / "data"
    frontend_dist_dir: Path = PROJECT_ROOT / "frontend" / "dist"
    rate_limit_enabled: bool = True

    @field_validator("cors_origins", "recaptcha_allowed_hostnames", mode="before")
    @classmethod
    def assemble_csv_list(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("gemini_thinking_level", mode="before")
    @classmethod
    def normalize_thinking_level(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return self.cors_origins if isinstance(self.cors_origins, list) else []

    @property
    def recaptcha_allowed_hostname_set(self) -> set[str]:
        configured = self.recaptcha_allowed_hostnames if isinstance(self.recaptcha_allowed_hostnames, list) else []
        if configured:
            return {host.lower() for host in configured}
        if self.environment == "production":
            site_host = urlparse(self.site_url).hostname
            if site_host:
                return {site_host.lower()}
        return set()


@functools.lru_cache
def get_settings() -> Settings:
    return Settings()
