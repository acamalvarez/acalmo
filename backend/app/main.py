from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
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

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self' https://www.google.com https://www.gstatic.com; "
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

STREAMING_PATHS = frozenset({"/api/v1/twin/chat"})
STATIC_MEDIA_PREFIXES = ("img/", "pdf/")
STATIC_MEDIA_CACHE_CONTROL = "public, max-age=604800, stale-while-revalidate=2592000"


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
    """Pure ASGI middleware applying security and asset cache headers without buffering streams."""

    def __init__(self, app: ASGIApp, *, is_production: bool) -> None:
        self.app = app
        self.is_production = is_production

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("X-Frame-Options", "DENY")
                headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
                headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
                if path not in {"/docs", "/redoc"}:
                    headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
                if self.is_production:
                    headers.setdefault(
                        "Strict-Transport-Security",
                        "max-age=31536000; includeSubDomains; preload",
                    )
                status_code = int(message.get("status", 200))
                if path.startswith("/assets/") and 200 <= status_code < 300:
                    headers["Cache-Control"] = "public, max-age=31536000, immutable"
            await send(message)

        await self.app(scope, receive, send_with_headers)


def _inject_bootstrap_data(index_html: str, payload_json: str) -> bytes:
    safe_json = (
        payload_json.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    script_tag = f'<script id="portfolio-data" type="application/json">{safe_json}</script>'
    if "</body>" in index_html:
        hydrated = index_html.replace("</body>", f"{script_tag}</body>", 1)
    else:
        hydrated = f"{index_html}{script_tag}"
    return hydrated.encode("utf-8")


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
    application.add_middleware(SecurityHeadersMiddleware, is_production=is_production)

    application.include_router(seo.router)
    application.include_router(portfolio.router, prefix="/api/v1")
    application.include_router(contact.router, prefix="/api/v1")
    application.include_router(twin.router, prefix="/api/v1")

    dist_dir = app_settings.frontend_dist_dir
    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    bootstrapped_index_bytes: bytes | None = None
    index_file_path = dist_dir / "index.html"
    if index_file_path.is_file():
        bootstrapped_index_bytes = _inject_bootstrap_data(
            index_file_path.read_text(encoding="utf-8"),
            portfolio_json_bytes.decode("utf-8"),
        )
    resolved_dist_dir = dist_dir.resolve() if dist_dir.is_dir() else None

    @application.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> Response:
        if (
            full_path == "api"
            or full_path.startswith("api/")
            or (is_production and full_path in {"docs", "redoc", "openapi.json"})
        ):
            raise HTTPException(status_code=404, detail="Not Found")

        if not dist_dir.is_dir():
            raise HTTPException(status_code=404, detail="Frontend build not found")

        if full_path in {"", "index.html"}:
            if bootstrapped_index_bytes is not None:
                return Response(
                    content=bootstrapped_index_bytes,
                    media_type="text/html; charset=utf-8",
                    headers={"Cache-Control": "no-cache"},
                )
            if index_file_path.is_file():
                return FileResponse(index_file_path, headers={"Cache-Control": "no-cache"})
            raise HTTPException(status_code=404, detail="Frontend build not found")

        if "\x00" in full_path:
            raise HTTPException(status_code=404, detail="Not Found")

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
            return FileResponse(candidate, headers={"Cache-Control": cache_control})

        raise HTTPException(status_code=404, detail="Not Found")

    return application


app = create_app()
