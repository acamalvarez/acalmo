import logging
import math

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)

RECAPTCHA_VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"


async def verify_recaptcha(
    token: str,
    remote_ip: str,
    settings: Settings,
    expected_action: str = "contact",
    http_client: httpx.AsyncClient | None = None,
) -> bool:
    """Verify a Google reCAPTCHA v3 token, its action, and its score threshold."""
    if not settings.recaptcha_enabled:
        return True

    secret_key = settings.recaptcha_secret_key.strip()
    if not token or not secret_key:
        return False

    form_data = {
        "secret": secret_key,
        "response": token,
        "remoteip": remote_ip,
    }
    try:
        if http_client is not None:
            response = await http_client.post(RECAPTCHA_VERIFY_URL, data=form_data, timeout=5.0)
        else:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(RECAPTCHA_VERIFY_URL, data=form_data)
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError):
        logger.exception("Failed to verify reCAPTCHA token")
        return False

    if not isinstance(data, dict):
        logger.warning(
            "Unexpected non-object reCAPTCHA verification response",
            extra={"structured": {"event": "recaptcha_invalid_response"}},
        )
        return False

    success = bool(data.get("success", False))
    if not success:
        logger.warning(
            "reCAPTCHA verification rejected token",
            extra={
                "structured": {
                    "event": "recaptcha_failed",
                    "error_codes": data.get("error-codes"),
                }
            },
        )
        return False

    action = data.get("action")
    if expected_action and action != expected_action:
        logger.warning(
            "reCAPTCHA action mismatch",
            extra={
                "structured": {
                    "event": "recaptcha_action_mismatch",
                    "expected": expected_action,
                    "actual": action,
                }
            },
        )
        return False

    allowed_hostnames = settings.recaptcha_allowed_hostname_set
    if allowed_hostnames:
        hostname = data.get("hostname")
        if not isinstance(hostname, str) or hostname.lower() not in allowed_hostnames:
            logger.warning(
                "reCAPTCHA hostname mismatch",
                extra={
                    "structured": {
                        "event": "recaptcha_hostname_mismatch",
                        "expected": sorted(allowed_hostnames),
                        "actual": hostname,
                    }
                },
            )
            return False

    raw_score = data.get("score")
    if isinstance(raw_score, bool) or not isinstance(raw_score, int | float | str):
        logger.warning(
            "reCAPTCHA response missing valid score",
            extra={"structured": {"event": "recaptcha_invalid_score", "score": raw_score}},
        )
        return False

    try:
        score = float(raw_score)
    except ValueError:
        logger.warning(
            "reCAPTCHA response contained non-numeric score",
            extra={"structured": {"event": "recaptcha_invalid_score", "score": raw_score}},
        )
        return False

    if not math.isfinite(score):
        logger.warning(
            "reCAPTCHA response contained non-finite score",
            extra={"structured": {"event": "recaptcha_invalid_score", "score": raw_score}},
        )
        return False

    return score >= settings.recaptcha_required_score
