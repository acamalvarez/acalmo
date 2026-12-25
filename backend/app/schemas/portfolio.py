from datetime import date
from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import AfterValidator, BaseModel, EmailStr, Field, computed_field


def _validate_http_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Expected a valid http(s) URL, got {value!r}")
    return value


def _validate_optional_http_url(value: str) -> str:
    if not value:
        return value
    return _validate_http_url(value)


def _validate_safe_asset_url(value: str) -> str:
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ValueError(f"Asset URL must not contain control characters, got {value!r}")
    if value.startswith("/") and not value.startswith("//"):
        return value
    return _validate_http_url(value)


def _validate_optional_safe_asset_url(value: str) -> str:
    if not value:
        return value
    return _validate_safe_asset_url(value)


HttpUrlStr = Annotated[str, AfterValidator(_validate_http_url)]
OptionalHttpUrlStr = Annotated[str, AfterValidator(_validate_optional_http_url)]
SafeAssetUrlStr = Annotated[str, AfterValidator(_validate_safe_asset_url)]
OptionalSafeAssetUrlStr = Annotated[str, AfterValidator(_validate_optional_safe_asset_url)]


class StatItem(BaseModel):
    value: str
    label: str


class SocialLink(BaseModel):
    name: str
    url: HttpUrlStr
    icon: str


class Certification(BaseModel):
    name: str
    issuer: str
    badge_id: str
    url: HttpUrlStr


class FocusArea(BaseModel):
    title: str
    description: str


class Profile(BaseModel):
    name: str
    short_name: str
    brand: str
    role: str
    tagline: str
    bio: str
    about_paragraphs: list[str] = Field(default_factory=list)
    focus_areas: list[FocusArea] = Field(default_factory=list)
    location: str
    email: EmailStr
    phone: str = ""
    resume_url: SafeAssetUrlStr
    about_image_url: OptionalSafeAssetUrlStr = ""
    about_image_alt: str = ""
    avatar_url: SafeAssetUrlStr
    avatar_alt: str = ""
    stats: list[StatItem] = Field(default_factory=list)
    socials: list[SocialLink] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)


class Project(BaseModel):
    id: str
    title: str
    description: str
    highlights: list[str] = Field(default_factory=list)
    url: HttpUrlStr
    repo_url: OptionalHttpUrlStr = ""
    image: SafeAssetUrlStr
    image_alt: str = ""
    og_image: OptionalSafeAssetUrlStr = ""
    status: str = ""
    tags: list[str] = Field(default_factory=list)
    featured: bool = True
    active: bool = True


class Skill(BaseModel):
    id: str
    name: str
    start_date: date
    end_date: date | None = None
    subskills: list[str] = Field(default_factory=list)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def experience_label(self) -> str:
        end = self.end_date or date.today()
        years = max(end.year - self.start_date.year, 1)
        unit = "year" if years == 1 else "years"
        return f"More than {years} {unit}"


class Qualification(BaseModel):
    id: str
    qualification_type: Literal["edu", "work"]
    title: str
    subtitle: str
    start_date: date
    end_date: date | None = None
    description: str = ""

    @computed_field  # type: ignore[prop-decorator]
    @property
    def years(self) -> str:
        end_label = str(self.end_date.year) if self.end_date else "Present"
        return f"{self.start_date.year} - {end_label}"


class Publication(BaseModel):
    id: str
    title: str
    venue: str = ""
    year: int | None = None
    url: HttpUrlStr
    featured: bool = True


class PublicConfig(BaseModel):
    recaptcha_enabled: bool
    recaptcha_site_key: str


class PortfolioResponse(BaseModel):
    profile: Profile
    projects: list[Project]
    skills: list[Skill]
    educations: list[Qualification]
    works: list[Qualification]
    publications: list[Publication]
    config: PublicConfig
