from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, Request
from fastapi.responses import PlainTextResponse, Response

from app.config import Settings, get_settings
from app.services.content import PortfolioContent
from app.services.seo import canonical_origin, compute_data_lastmod, render_llms_txt

router = APIRouter(tags=["SEO & Health"])

SEO_CACHE_CONTROL = "public, max-age=3600"


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}


@router.get("/robots.txt", response_class=PlainTextResponse)
async def robots_txt(settings: Settings = Depends(get_settings)) -> PlainTextResponse:
    site = canonical_origin(settings.site_url)
    # /pdf/ is intentionally NOT disallowed so crawlers can fetch the resume PDF
    # and observe its X-Robots-Tag: noindex, nofollow header.
    body = f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {site}/sitemap.xml\n"
    return PlainTextResponse(content=body, headers={"Cache-Control": SEO_CACHE_CONTROL})


@router.get("/sitemap.xml")
async def sitemap_xml(request: Request, settings: Settings = Depends(get_settings)) -> Response:
    site = escape(canonical_origin(settings.site_url))
    lastmod = escape(compute_data_lastmod(settings.data_dir))
    content: PortfolioContent = request.app.state.portfolio_content

    urls = [f"{site}/", *(f"{site}/projects/{escape(project.id)}" for project in content.projects)]
    entries = "\n".join(f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{lastmod}</lastmod>\n  </url>" for loc in urls)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n"
        "</urlset>\n"
    )
    return Response(
        content=xml,
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": SEO_CACHE_CONTROL},
    )


@router.get("/llms.txt", response_class=PlainTextResponse)
async def llms_txt(request: Request, settings: Settings = Depends(get_settings)) -> PlainTextResponse:
    content: PortfolioContent = request.app.state.portfolio_content
    body = render_llms_txt(content, settings)
    return PlainTextResponse(content=body, headers={"Cache-Control": SEO_CACHE_CONTROL})
