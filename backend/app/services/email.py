import html
import logging

import httpx
import resend
from resend.exceptions import NoContentError, ResendError
from resend.http_client_httpx import HTTPXClient

from app.config import Settings
from app.schemas.contact import ContactRequest

logger = logging.getLogger(__name__)

RESEND_TIMEOUT_SECONDS = 10


class EmailDeliveryError(Exception):
    """Raised when the upstream transactional email provider rejects or fails delivery."""


def _render_contact_html(payload: ContactRequest) -> str:
    """Render an HTML-escaped contact email body."""
    escaped_name = html.escape(payload.name, quote=True)
    escaped_email = html.escape(str(payload.email), quote=True)
    escaped_subject = html.escape(payload.subject, quote=True)
    escaped_message = (
        html.escape(payload.message, quote=True).replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")
    )
    return (
        f"<p><strong>From:</strong> {escaped_name} &lt;{escaped_email}&gt;</p>"
        f"<p><strong>Subject:</strong> {escaped_subject}</p>"
        f"<p>{escaped_message}</p>"
    )


async def send_contact_email(
    payload: ContactRequest,
    settings: Settings,
    http_client: httpx.AsyncClient | None = None,
) -> None:
    """Send contact submission via the official Resend Python SDK, or log in local dev when unconfigured."""
    from_email = settings.contact_from_email.strip()
    to_emails = [addr.strip() for addr in settings.contact_to_email.split(",") if addr.strip()]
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
                    "from": from_email,
                    "to": to_emails,
                    "reply_to": str(payload.email),
                    "subject": payload.subject,
                }
            },
        )
        return

    if not from_email or not to_emails:
        logger.error(
            "CONTACT_FROM_EMAIL or CONTACT_TO_EMAIL is not configured",
            extra={
                "structured": {
                    "event": "contact_email_invalid_config",
                    "has_from": bool(from_email),
                    "has_to": bool(to_emails),
                }
            },
        )
        raise EmailDeliveryError("Email sender or recipient is not configured")

    text_body = f"From: {payload.name} <{payload.email}>\n\n{payload.message}"
    params: resend.Emails.SendParams = {
        "from": from_email,
        "to": to_emails,
        "reply_to": str(payload.email),
        "subject": f"[acalmo.me] {payload.subject}",
        "html": _render_contact_html(payload),
        "text": text_body,
    }

    resend.api_key = api_key
    resend.default_async_http_client = (
        HTTPXClient(timeout=RESEND_TIMEOUT_SECONDS, client=http_client)
        if http_client is not None
        else HTTPXClient(timeout=RESEND_TIMEOUT_SECONDS)
    )

    try:
        response = await resend.Emails.send_async(params)
    except ResendError as exc:
        logger.error(
            "Resend email delivery failed",
            extra={
                "structured": {
                    "event": "contact_email_failed",
                    "status_code": exc.code,
                    "error_type": exc.error_type,
                    "error_message": exc.message,
                    "suggested_action": exc.suggested_action,
                    "from": from_email,
                    "to": to_emails,
                }
            },
            exc_info=True,
        )
        raise EmailDeliveryError("Failed to deliver email via Resend") from exc
    except NoContentError as exc:
        logger.error(
            "Resend returned an empty response",
            extra={
                "structured": {
                    "event": "contact_email_empty_response",
                    "from": from_email,
                    "to": to_emails,
                }
            },
            exc_info=True,
        )
        raise EmailDeliveryError("Failed to deliver email via Resend") from exc

    logger.info(
        "Contact email sent via Resend",
        extra={
            "structured": {
                "event": "contact_email_sent",
                "email_id": response.get("id"),
                "from": from_email,
                "to": to_emails,
            }
        },
    )
