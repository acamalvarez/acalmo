import hashlib

from fastapi import APIRouter, Depends, Request, Response

from app.config import Settings, get_settings
from app.schemas.portfolio import PortfolioResponse, PublicConfig
from app.services.content import PortfolioContent

router = APIRouter(tags=["Portfolio"])

PORTFOLIO_CACHE_CONTROL = "public, max-age=300, stale-while-revalidate=86400"


def build_portfolio_response(content: PortfolioContent, settings: Settings) -> PortfolioResponse:
    return PortfolioResponse(
        profile=content.profile,
        projects=content.projects,
        skills=content.skills,
        educations=content.educations,
        works=content.works,
        publications=content.publications,
        config=PublicConfig(
            recaptcha_enabled=settings.recaptcha_enabled,
            recaptcha_site_key=settings.recaptcha_site_key if settings.recaptcha_enabled else "",
        ),
    )


def portfolio_cache_key(content: PortfolioContent, settings: Settings) -> tuple[int, bool, str]:
    return (id(content), settings.recaptcha_enabled, settings.recaptcha_site_key)


def serialize_portfolio_payload(content: PortfolioContent, settings: Settings) -> tuple[bytes, str]:
    payload_bytes = build_portfolio_response(content, settings).model_dump_json().encode("utf-8")
    etag = f'"{hashlib.sha256(payload_bytes).hexdigest()[:16]}"'
    return payload_bytes, etag


def _normalize_etag(tag: str) -> str:
    stripped = tag.strip()
    if stripped.startswith(("W/", "w/")):
        stripped = stripped[2:].strip()
    return stripped


def _if_none_match_matches(header_value: str | None, current_etag: str) -> bool:
    if not header_value:
        return False
    target = _normalize_etag(current_etag)
    for raw_candidate in header_value.split(","):
        candidate = raw_candidate.strip()
        if candidate == "*" or _normalize_etag(candidate) == target:
            return True
    return False


def get_portfolio_content(request: Request) -> PortfolioContent:
    content: PortfolioContent = request.app.state.portfolio_content
    return content


@router.get("/portfolio", response_model=PortfolioResponse)
async def read_portfolio(
    request: Request,
    content: PortfolioContent = Depends(get_portfolio_content),
    settings: Settings = Depends(get_settings),
) -> Response:
    current_key = portfolio_cache_key(content, settings)
    cached_key: object = getattr(request.app.state, "portfolio_cache_key", None)
    cached_payload: bytes | None = getattr(request.app.state, "portfolio_json_bytes", None)
    cached_etag: str | None = getattr(request.app.state, "portfolio_etag", None)
    if cached_key == current_key and cached_payload is not None and cached_etag is not None:
        payload_bytes, etag = cached_payload, cached_etag
    else:
        payload_bytes, etag = serialize_portfolio_payload(content, settings)

    headers = {
        "Cache-Control": PORTFOLIO_CACHE_CONTROL,
        "ETag": etag,
    }
    if _if_none_match_matches(request.headers.get("if-none-match"), etag):
        return Response(status_code=304, headers=headers)

    return Response(content=payload_bytes, media_type="application/json", headers=headers)
