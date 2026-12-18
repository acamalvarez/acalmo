import asyncio
import inspect
import logging
from collections.abc import AsyncGenerator

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.config import Settings, get_settings
from app.core.rate_limit import get_client_ip, is_rate_limit_exempt, limiter
from app.routers.contact import get_http_client
from app.routers.portfolio import get_portfolio_content
from app.schemas.chat import ChatRequest
from app.services.captcha import verify_recaptcha
from app.services.content import PortfolioContent
from app.services.digital_twin import get_chat_stream, get_genai_client

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/twin", tags=["Digital Twin"])


@router.post("/chat")
@limiter.limit("10/minute", exempt_when=is_rate_limit_exempt)
async def chat(
    request: Request,
    payload: ChatRequest,
    settings: Settings = Depends(get_settings),
    portfolio: PortfolioContent = Depends(get_portfolio_content),
    http_client: httpx.AsyncClient | None = Depends(get_http_client),
) -> StreamingResponse:
    client_ip = get_client_ip(request)
    if not await verify_recaptcha(
        payload.captcha_token,
        client_ip,
        settings,
        expected_action="twin_chat",
        http_client=http_client,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="reCAPTCHA verification failed. Please try again.",
        )

    try:
        client = get_genai_client(settings)
        async with asyncio.timeout(settings.gemini_init_timeout_seconds):
            response = await get_chat_stream(payload.message, client, settings, portfolio)
    except Exception as exc:
        logger.exception("Failed to initialize Digital Twin stream")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is temporarily unavailable. Please try again later.",
        ) from exc

    async def generate() -> AsyncGenerator[str]:
        yielded_any = False
        try:
            async with asyncio.timeout(settings.gemini_stream_timeout_seconds):
                async for chunk in response:
                    if chunk.text is not None:
                        yielded_any = True
                        yield chunk.text
        except TimeoutError:
            logger.warning("Timed out while streaming Digital Twin response")
            if yielded_any:
                yield "\n\n*(Response timed out. Please try again.)*"
            else:
                yield "Sorry, the assistant took too long to respond. Please try again later."
        except Exception:
            logger.exception("Error while streaming Digital Twin response")
            if yielded_any:
                yield "\n\n*(Response interrupted. Please try again.)*"
            else:
                yield "Sorry, the assistant encountered an error. Please try again later."
        finally:
            aclose = getattr(response, "aclose", None)
            if callable(aclose):
                try:
                    close_result = aclose()
                    if inspect.isawaitable(close_result):
                        await close_result
                except Exception:
                    logger.debug("Failed to close Digital Twin upstream stream", exc_info=True)

    return StreamingResponse(
        generate(),
        media_type="text/plain; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
