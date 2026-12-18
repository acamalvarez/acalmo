import logging

import httpx

from app.config import Settings
from app.schemas.contact import ContactRequest

logger = logging.getLogger(__name__)

RESEND_EMAILS_URL = "https://api.resend.com/emails"


class EmailDeliveryError(Exception):
    """Raised when the upstream transactional email provider rejects or fails delivery."""


async def send_contact_email(
    payload: ContactRequest,
    settings: Settings,
    http_client: httpx.AsyncClient | None = None,
) -> None:
    """Send contact submission via Resend HTTP API, or log in local dev when unconfigured."""
    text_body = f"From: {payload.name} <{payload.email}>\n\n{payload.message}"

    api_key = settings.resend_api_key.strip()
    if not api_key:
        if settings.environment == "production":
            logger.error(
                "RESEND_API_KEY is not configured in production; refusing to silently drop contact submission",
                extra={"structured": {"event": "contact_email_unconfigured_prod"}},
            )
            raise EmailDeliveryError("Email delivery service is not configured")

        logger.info(
            "RESEND_API_KEY not configured; logging contact email instead of sending",
            extra={
                "structured": {
                    "event": "contact_email_dev_log",
                    "from": settings.contact_from_email,
                    "to": settings.contact_to_email,
                    "reply_to": str(payload.email),
                    "subject": payload.subject,
                }
            },
        )
        return

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    json_payload = {
        "from": settings.contact_from_email,
        "to": [settings.contact_to_email],
        "reply_to": str(payload.email),
        "subject": f"[acalmo.me] {payload.subject}",
        "text": text_body,
    }
    try:
        if http_client is not None:
            response = await http_client.post(
                RESEND_EMAILS_URL,
                headers=headers,
                json=json_payload,
                timeout=10.0,
            )
        else:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(RESEND_EMAILS_URL, headers=headers, json=json_payload)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        logger.exception("Resend email delivery failed")
        raise EmailDeliveryError("Failed to deliver email via Resend") from exc
