import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.config import Settings, get_settings
from app.core.rate_limit import get_client_ip, is_rate_limit_exempt, limiter
from app.schemas.contact import ContactRequest, ContactResponse
from app.services.captcha import verify_recaptcha
from app.services.email import EmailDeliveryError, send_contact_email

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Contact"])


def get_http_client(request: Request) -> httpx.AsyncClient | None:
    client: httpx.AsyncClient | None = getattr(request.app.state, "http_client", None)
    return client


@router.post("/contact", response_model=ContactResponse, status_code=status.HTTP_200_OK)
@limiter.limit("5/minute", exempt_when=is_rate_limit_exempt)
async def submit_contact(
    request: Request,
    payload: ContactRequest,
    settings: Settings = Depends(get_settings),
    http_client: httpx.AsyncClient | None = Depends(get_http_client),
) -> ContactResponse:
    client_ip = get_client_ip(request)

    # Honeypot trap: silently accept bot submissions without sending email.
    if payload.website.strip():
        logger.warning(
            "Honeypot triggered on contact submission",
            extra={"structured": {"event": "contact_honeypot_dropped", "ip": client_ip}},
        )
        return ContactResponse(message="Message sent successfully!")

    if not await verify_recaptcha(
        payload.captcha_token,
        client_ip,
        settings,
        expected_action="contact",
        http_client=http_client,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="reCAPTCHA verification failed. Please try again.",
        )

    # Emit structured submission metadata to Cloud Logging for auditability without logging full message body.
    logger.info(
        "Contact form submission received",
        extra={
            "structured": {
                "event": "contact_submitted",
                "name": payload.name,
                "email": str(payload.email),
                "subject": payload.subject,
                "message_length": len(payload.message),
                "ip": client_ip,
            }
        },
    )

    try:
        await send_contact_email(payload, settings, http_client=http_client)
    except EmailDeliveryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send your message right now. Please try again or email directly.",
        ) from exc

    return ContactResponse(message="Message sent successfully!")
