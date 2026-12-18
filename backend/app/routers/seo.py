from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse, Response

from app.config import Settings, get_settings

router = APIRouter(tags=["SEO & Health"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}


@router.get("/robots.txt", response_class=PlainTextResponse)
async def robots_txt(settings: Settings = Depends(get_settings)) -> PlainTextResponse:
    site = settings.site_url.rstrip("/")
    body = f"User-agent: *\nAllow: /\n\nSitemap: {site}/sitemap.xml\n"
    return PlainTextResponse(content=body)


@router.get("/sitemap.xml")
async def sitemap_xml(settings: Settings = Depends(get_settings)) -> Response:
    site = escape(settings.site_url.rstrip("/"))
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{site}/</loc>\n"
        "    <changefreq>weekly</changefreq>\n"
        "    <priority>0.8</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )
    return Response(content=xml, media_type="application/xml")
