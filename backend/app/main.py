from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.rate_limit import limiter
from app.routers import contact, portfolio, seo, twin
from app.routers.portfolio import portfolio_cache_key, serialize_portfolio_payload
from app.services.content import load_portfolio_content
from app.services.seo import (
    build_home_seo_head,
    build_project_seo_head,
    canonical_origin,
    compute_data_lastmod,
    extract_inline_script_sha256,
    if_none_match_matches,
    inject_bootstrap_script,
    render_html_page,
    render_not_found_html,
)


def build_content_security_policy(theme_script_hash: str | None = None) -> str:
    script_sources = "'self'"
    if theme_script_hash:
        script_sources = f"{script_sources} '{theme_script_hash}'"
    script_sources = f"{script_sources} https://www.google.com https://www.gstatic.com"
    return (
        "default-src 'self'; "
        f"script-src {script_sources}; "
        "style-src 'self' 'unsafe-inline'; "
        "font-src 'self'; "
        "img-src 'self' data:; "
        "connect-src 'self' https://www.google.com; "
        "frame-src https://www.google.com https://www.gstatic.com; "
        "form-action 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "frame-ancestors 'none'"
    )


CONTENT_SECURITY_POLICY = build_content_security_policy()

STREAMING_PATHS = frozenset({"/api/v1/twin/chat"})
STATIC_MEDIA_PREFIXES = ("img/", "pdf/")
STATIC_MEDIA_CACHE_CONTROL = "public, max-age=604800, stale-while-revalidate=2592000"
NOINDEX_EXACT_PATHS = frozenset({"/api", "/health", "/docs", "/redoc", "/openapi.json", "/pdf"})
NOINDEX_PREFIXES = ("/api/", "/pdf/")
CRAWLER_META_PATHS = frozenset({"/robots.txt", "/sitemap.xml"})
STATIC_ASSET_EXTENSIONS = frozenset(
    {
        ".js",
        ".css",
        ".map",
        ".webp",
        ".avif",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".svg",
        ".ico",
        ".woff",
        ".woff2",
        ".json",
        ".webmanifest",
        ".pdf",
        ".xml",
        ".txt",
    }
)


def _extract_request_host(scope: Scope) -> str:
    raw_host = ""
    for name, value in scope.get("headers", ()):
        if name == b"host":
            raw_host = value.decode("latin1").strip()
            break
    if not raw_host:
        return ""
    if raw_host.startswith("["):
        end_bracket = raw_host.find("]")
        return raw_host[: end_bracket + 1].lower() if end_bracket != -1 else raw_host.lower()
    return raw_host.split(":", 1)[0].strip().lower()


def _should_noindex_path(path: str) -> bool:
    return path in NOINDEX_EXACT_PATHS or path.startswith(NOINDEX_PREFIXES)


def _is_asset_like_path(full_path: str) -> bool:
    lower = full_path.lower()
    dot_idx = lower.rfind(".")
    slash_idx = lower.rfind("/")
    if dot_idx <= slash_idx:
        return False
    return lower[dot_idx:] in STATIC_ASSET_EXTENSIONS


class _BodyTooLargeError(Exception):
    """Sentinel raised when a streamed request body exceeds max_request_body_bytes."""


class MaxBodySizeMiddleware:
    """Reject HTTP requests whose declared or streamed payload exceeds max_bytes."""

    def __init__(self, app: ASGIApp, max_bytes: int = 65536) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        for name, value in scope.get("headers", ()):
            if name == b"content-length":
                try:
                    declared = int(value.decode("latin1").strip())
                except ValueError:
                    response = JSONResponse({"detail": "Invalid Content-Length header."}, status_code=400)
                    await response(scope, receive, send)
                    return
                if declared > self.max_bytes:
                    response = JSONResponse({"detail": "Request payload too large."}, status_code=413)
                    await response(scope, receive, send)
                    return

        received = 0
        response_started = False

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise _BodyTooLargeError()
            return message

        async def tracking_send(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, tracking_send)
        except _BodyTooLargeError:
            if not response_started:
                response = JSONResponse({"detail": "Request payload too large."}, status_code=413)
                await response(scope, receive, send)


class SelectiveGZipMiddleware:
    """Apply GZip compression while bypassing streamed responses to avoid chunk buffering."""

    def __init__(self, app: ASGIApp, minimum_size: int = 500) -> None:
        self.app = app
        self.gzip_app = GZipMiddleware(app, minimum_size=minimum_size)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope.get("path") in STREAMING_PATHS:
            await self.app(scope, receive, send)
            return
        await self.gzip_app(scope, receive, send)


class SecurityHeadersMiddleware:
    """Pure ASGI middleware applying security, canonical host, indexing, and asset cache headers."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        is_production: bool,
        canonical_site_url: str = "https://acalmo.me",
        csp: str = CONTENT_SECURITY_POLICY,
    ) -> None:
        self.app = app
        self.is_production = is_production
        self.canonical_origin = canonical_origin(canonical_site_url)
        self.canonical_host = (urlparse(canonical_site_url).hostname or "").lower()
        self.csp = csp

    def _apply_security_headers(self, headers: MutableHeaders, path: str, request_host: str) -> None:
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if path not in {"/docs", "/redoc"}:
            headers.setdefault("Content-Security-Policy", self.csp)
        if self.is_production:
            headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains; preload",
            )

        is_non_canonical_host = bool(
            self.is_production and self.canonical_host and request_host and request_host != self.canonical_host
        )
        should_noindex = _should_noindex_path(path) or is_non_canonical_host
        if not should_noindex and not self.is_production and path not in CRAWLER_META_PATHS:
            should_noindex = True
        if should_noindex:
            headers.setdefault("X-Robots-Tag", "noindex, nofollow")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        request_host = _extract_request_host(scope)

        if (
            self.is_production
            and self.canonical_host
            and request_host == f"www.{self.canonical_host}"
            and path != "/health"
        ):
            normalized_path = "/" + path.lstrip("/")
            query_bytes = scope.get("query_string", b"")
            location = f"{self.canonical_origin}{normalized_path}"
            if query_bytes:
                location = f"{location}?{query_bytes.decode('latin1')}"
            redirect = RedirectResponse(url=location, status_code=301)
            self._apply_security_headers(redirect.headers, path, request_host)
            await redirect(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                self._apply_security_headers(headers, path, request_host)
                status_code = int(message.get("status", 200))
                if path.startswith("/assets/") and 200 <= status_code < 300:
                    headers["Cache-Control"] = "public, max-age=31536000, immutable"
            await send(message)

        await self.app(scope, receive, send_with_headers)


def _inject_bootstrap_data(index_html: str, payload_json: str) -> bytes:
    return inject_bootstrap_script(index_html, payload_json).encode("utf-8")


def _html_response(content_bytes: bytes, etag: str, if_none_match: str | None) -> Response:
    headers = {"Cache-Control": "no-cache", "ETag": etag}
    if if_none_match_matches(if_none_match, etag):
        return Response(status_code=304, headers=headers)
    return Response(content=content_bytes, media_type="text/html; charset=utf-8", headers=headers)


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging()
    is_production = app_settings.environment == "production"

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        if not hasattr(application.state, "portfolio_content"):
            application.state.portfolio_content = load_portfolio_content(app_settings.data_dir)
        async with httpx.AsyncClient(timeout=10.0) as http_client:
            application.state.http_client = http_client
            try:
                yield
            finally:
                application.state.http_client = None

    application = FastAPI(
        title="Acalmo API",
        version="0.2.0",
        lifespan=lifespan,
        docs_url=None if is_production else "/docs",
        redoc_url=None if is_production else "/redoc",
        openapi_url=None if is_production else "/openapi.json",
    )

    # Validate YAML early so misconfigured content fails fast on startup and works with sync TestClient.
    portfolio_content = load_portfolio_content(app_settings.data_dir)
    portfolio_json_bytes, portfolio_etag = serialize_portfolio_payload(portfolio_content, app_settings)
    portfolio_json_str = portfolio_json_bytes.decode("utf-8")
    lastmod = compute_data_lastmod(app_settings.data_dir)

    application.state.portfolio_content = portfolio_content
    application.state.portfolio_cache_key = portfolio_cache_key(portfolio_content, app_settings)
    application.state.portfolio_json_bytes = portfolio_json_bytes
    application.state.portfolio_etag = portfolio_etag
    application.state.trusted_proxy_count = app_settings.trusted_proxy_count
    application.state.rate_limit_enabled = app_settings.rate_limit_enabled
    application.state.rate_limit_namespace = f"app-{id(application)}"
    application.state.http_client = None
    application.state.limiter = limiter
    application.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

    if settings is not None:
        application.dependency_overrides[get_settings] = lambda: app_settings

    dist_dir = app_settings.frontend_dist_dir
    index_file_path = dist_dir / "index.html"
    theme_script_hash: str | None = None
    home_page: tuple[bytes, str] | None = None
    project_pages: dict[str, tuple[bytes, str]] = {}
    not_found_html = render_not_found_html(portfolio_content.profile.brand)

    if index_file_path.is_file():
        index_html_text = index_file_path.read_text(encoding="utf-8")
        theme_script_hash = extract_inline_script_sha256(index_html_text)
        home_seo_head = build_home_seo_head(
            portfolio_content,
            app_settings,
            lastmod,
            is_production=is_production,
        )
        home_page = render_html_page(index_html_text, home_seo_head, portfolio_json_str)

        for project in portfolio_content.projects:
            project_index_path = dist_dir / "projects" / project.id / "index.html"
            project_template = (
                project_index_path.read_text(encoding="utf-8") if project_index_path.is_file() else index_html_text
            )
            project_seo_head = build_project_seo_head(
                portfolio_content,
                project,
                app_settings,
                lastmod,
                is_production=is_production,
            )
            project_pages[project.id] = render_html_page(project_template, project_seo_head, portfolio_json_str)

    csp = build_content_security_policy(theme_script_hash)

    # Middleware order (LIFO): SecurityHeaders -> CORS -> SelectiveGZip -> MaxBodySize -> Router
    application.add_middleware(MaxBodySizeMiddleware, max_bytes=app_settings.max_request_body_bytes)
    application.add_middleware(SelectiveGZipMiddleware, minimum_size=500)
    if app_settings.cors_origin_list:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=app_settings.cors_origin_list,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type", "Accept"],
        )
    application.add_middleware(
        SecurityHeadersMiddleware,
        is_production=is_production,
        canonical_site_url=app_settings.site_url,
        csp=csp,
    )

    application.include_router(seo.router)
    application.include_router(portfolio.router, prefix="/api/v1")
    application.include_router(contact.router, prefix="/api/v1")
    application.include_router(twin.router, prefix="/api/v1")

    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    resolved_dist_dir = dist_dir.resolve() if dist_dir.is_dir() else None

    @application.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str, request: Request) -> Response:
        if (
            full_path == "api"
            or full_path.startswith("api/")
            or (is_production and full_path in {"docs", "redoc", "openapi.json"})
        ):
            raise HTTPException(status_code=404, detail="Not Found")

        if "\x00" in full_path:
            raise HTTPException(status_code=404, detail="Not Found")

        if not dist_dir.is_dir():
            raise HTTPException(status_code=404, detail="Frontend build not found")

        if full_path == "index.html":
            return RedirectResponse(url="/", status_code=301)

        if full_path == "":
            if home_page is not None:
                return _html_response(home_page[0], home_page[1], request.headers.get("if-none-match"))
            if index_file_path.is_file():
                return FileResponse(index_file_path, headers={"Cache-Control": "no-cache"})
            raise HTTPException(status_code=404, detail="Frontend build not found")

        if full_path.startswith("projects/"):
            stripped = full_path.rstrip("/")
            parts = stripped.split("/")
            if len(parts) == 2 and parts[1] in project_pages:
                project_id = parts[1]
                if full_path.endswith("/"):
                    return RedirectResponse(url=f"/projects/{project_id}", status_code=301)
                page_bytes, page_etag = project_pages[project_id]
                return _html_response(page_bytes, page_etag, request.headers.get("if-none-match"))

        try:
            target_root = resolved_dist_dir or dist_dir.resolve()
            candidate = (dist_dir / full_path).resolve()
            is_valid_file = candidate.is_file() and candidate.is_relative_to(target_root)
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=404, detail="Not Found") from exc

        if is_valid_file:
            cache_control = (
                STATIC_MEDIA_CACHE_CONTROL if full_path.startswith(STATIC_MEDIA_PREFIXES) else "public, max-age=86400"
            )
            media_type = "application/manifest+json" if candidate.suffix.lower() == ".webmanifest" else None
            return FileResponse(candidate, media_type=media_type, headers={"Cache-Control": cache_control})

        accept_header = request.headers.get("accept", "").lower()
        if "text/html" in accept_header and not _is_asset_like_path(full_path):
            return Response(
                content=not_found_html,
                status_code=404,
                media_type="text/html; charset=utf-8",
                headers={"X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-cache"},
            )

        raise HTTPException(status_code=404, detail="Not Found")

    return application


app = create_app()
