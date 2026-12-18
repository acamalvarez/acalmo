import json
import logging
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture
from starlette.requests import Request

from app.config import Settings
from app.core.rate_limit import get_client_ip, limiter
from app.main import create_app
from app.services.email import EmailDeliveryError

VALID_CONTACT = {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "subject": "Project Inquiry",
    "message": "Hello Andrés, let's collaborate!",
    "captcha_token": "test-token",
    "website": "",
}


def test_contact_valid_submission_dev_mode(client: TestClient) -> None:
    response = client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "Message sent successfully!"}


def test_contact_honeypot_silently_drops_without_sending(client: TestClient, mocker: MockerFixture) -> None:
    mock_send = mocker.patch("app.routers.contact.send_contact_email", new_callable=AsyncMock)
    spam = {**VALID_CONTACT, "website": "https://spam.example.com"}

    response = client.post("/api/v1/contact", json=spam)
    assert response.status_code == 200
    mock_send.assert_not_awaited()


def test_contact_validation_errors(client: TestClient) -> None:
    response = client.post(
        "/api/v1/contact",
        json={"name": "", "email": "not-an-email", "subject": "", "message": ""},
    )
    assert response.status_code == 422


def test_contact_recaptcha_failure_returns_400(test_settings: Settings, mocker: MockerFixture) -> None:
    strict_settings = test_settings.model_copy(
        update={
            "recaptcha_enabled": True,
            "recaptcha_secret_key": "secret",
            "recaptcha_required_score": 0.5,
        }
    )
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {"success": True, "score": 0.2, "action": "contact"}
    mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)

    limiter.reset()
    with TestClient(create_app(strict_settings)) as strict_client:
        response = strict_client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 400
    assert "reCAPTCHA" in response.json()["detail"]


def test_contact_recaptcha_action_mismatch_returns_400(test_settings: Settings, mocker: MockerFixture) -> None:
    strict_settings = test_settings.model_copy(
        update={
            "recaptcha_enabled": True,
            "recaptcha_secret_key": "secret",
            "recaptcha_required_score": 0.5,
        }
    )
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {"success": True, "score": 0.9, "action": "login"}
    mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)

    limiter.reset()
    with TestClient(create_app(strict_settings)) as strict_client:
        response = strict_client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 400
    assert "reCAPTCHA" in response.json()["detail"]


def test_contact_recaptcha_valid_action_and_score_succeeds(test_settings: Settings, mocker: MockerFixture) -> None:
    strict_settings = test_settings.model_copy(
        update={
            "recaptcha_enabled": True,
            "recaptcha_secret_key": "secret",
            "recaptcha_required_score": 0.5,
        }
    )
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {"success": True, "score": 0.9, "action": "contact"}
    mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)

    limiter.reset()
    with TestClient(create_app(strict_settings)) as strict_client:
        response = strict_client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 200


def test_contact_resend_delivery_sends_reply_to(test_settings: Settings, mocker: MockerFixture) -> None:
    resend_settings = test_settings.model_copy(update={"resend_api_key": "re_test_123"})
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_post = mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)

    limiter.reset()
    with TestClient(create_app(resend_settings)) as resend_client:
        response = resend_client.post("/api/v1/contact", json=VALID_CONTACT)

    assert response.status_code == 200
    mock_post.assert_awaited_once()
    sent_json = mock_post.call_args.kwargs["json"]
    assert sent_json["reply_to"] == "jane@example.com"
    assert sent_json["to"] == ["hi@acalmo.me"]


def test_contact_upstream_email_failure_returns_503(client: TestClient, mocker: MockerFixture) -> None:
    mocker.patch(
        "app.routers.contact.send_contact_email",
        new_callable=AsyncMock,
        side_effect=EmailDeliveryError("Resend down"),
    )
    response = client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 503


def test_contact_rate_limiting_isolates_x_forwarded_for_and_blocks_spoofing(client: TestClient) -> None:
    # Cloud Run appends the real client IP as the rightmost hop; rotating a spoofed
    # leftmost IP must not bypass rate limiting.
    for attempt in range(5):
        spoofed_headers = {"X-Forwarded-For": f"192.0.2.{attempt + 1}, 203.0.113.10"}
        resp = client.post("/api/v1/contact", json=VALID_CONTACT, headers=spoofed_headers)
        assert resp.status_code == 200

    blocked = client.post(
        "/api/v1/contact",
        json=VALID_CONTACT,
        headers={"X-Forwarded-For": "192.0.2.99, 203.0.113.10"},
    )
    assert blocked.status_code == 429

    other_client = client.post(
        "/api/v1/contact",
        json=VALID_CONTACT,
        headers={"X-Forwarded-For": "198.51.100.25"},
    )
    assert other_client.status_code == 200


def test_contact_rate_limiting_respects_trusted_proxy_count(test_settings: Settings) -> None:
    lb_settings = test_settings.model_copy(update={"trusted_proxy_count": 2})
    limiter.reset()
    with TestClient(create_app(lb_settings)) as lb_client:
        for attempt in range(5):
            headers = {"X-Forwarded-For": f"192.0.2.{attempt + 1}, 203.0.113.10, 35.191.0.1"}
            assert lb_client.post("/api/v1/contact", json=VALID_CONTACT, headers=headers).status_code == 200

        blocked = lb_client.post(
            "/api/v1/contact",
            json=VALID_CONTACT,
            headers={"X-Forwarded-For": "192.0.2.99, 203.0.113.10, 35.191.0.2"},
        )
        assert blocked.status_code == 429

        other = lb_client.post(
            "/api/v1/contact",
            json=VALID_CONTACT,
            headers={"X-Forwarded-For": "198.51.100.25, 35.191.0.1"},
        )
        assert other.status_code == 200
    limiter.reset()


def test_contact_production_missing_resend_api_key_returns_503(test_settings: Settings) -> None:
    prod_settings = test_settings.model_copy(
        update={
            "environment": "production",
            "resend_api_key": "",
            "recaptcha_enabled": False,
        }
    )
    limiter.reset()
    with TestClient(create_app(prod_settings)) as prod_client:
        response = prod_client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 503
    limiter.reset()


def test_contact_recaptcha_malformed_json_returns_400(test_settings: Settings, mocker: MockerFixture) -> None:
    strict_settings = test_settings.model_copy(
        update={
            "recaptcha_enabled": True,
            "recaptcha_secret_key": "secret",
            "recaptcha_required_score": 0.5,
        }
    )
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.side_effect = json.JSONDecodeError("Invalid JSON", "<html>", 0)
    mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)

    limiter.reset()
    with TestClient(create_app(strict_settings)) as strict_client:
        response = strict_client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 400
    limiter.reset()


@pytest.mark.parametrize(
    "payload",
    [
        {"success": False, "score": None, "error-codes": ["invalid-input-response"]},
        {"success": True, "action": "contact", "score": None},
        {"success": True, "action": "contact", "score": "not-a-number"},
        {"success": True, "action": "contact", "score": "NaN"},
        {"success": True, "action": "contact", "score": True},
        ["unexpected-list"],
    ],
)
def test_contact_recaptcha_invalid_payloads_return_400(
    payload: object,
    test_settings: Settings,
    mocker: MockerFixture,
) -> None:
    strict_settings = test_settings.model_copy(
        update={
            "recaptcha_enabled": True,
            "recaptcha_secret_key": "secret",
            "recaptcha_required_score": 0.5,
        }
    )
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = payload
    mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)

    limiter.reset()
    with TestClient(create_app(strict_settings)) as strict_client:
        response = strict_client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 400
    limiter.reset()


def test_contact_recaptcha_failed_token_logs_failure_not_action_mismatch(
    test_settings: Settings,
    mocker: MockerFixture,
    caplog: pytest.LogCaptureFixture,
) -> None:
    strict_settings = test_settings.model_copy(
        update={
            "recaptcha_enabled": True,
            "recaptcha_secret_key": "secret",
            "recaptcha_required_score": 0.5,
        }
    )
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {"success": False, "error-codes": ["timeout-or-duplicate"]}
    mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)

    limiter.reset()
    with caplog.at_level(logging.WARNING, logger="app.services.captcha"):
        with TestClient(create_app(strict_settings)) as strict_client:
            response = strict_client.post("/api/v1/contact", json=VALID_CONTACT)
    assert response.status_code == 400
    assert any("rejected token" in record.message for record in caplog.records)
    assert not any("action mismatch" in record.message for record in caplog.records)
    limiter.reset()


def test_get_client_ip_handles_duplicate_xff_headers(test_settings: Settings) -> None:
    application = create_app(test_settings)
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [
            (b"x-forwarded-for", b"192.0.2.1"),
            (b"x-forwarded-for", b"203.0.113.10"),
        ],
        "app": application,
    }
    assert get_client_ip(Request(scope)) == "203.0.113.10"


def test_contact_trusted_proxy_count_zero_ignores_xff(test_settings: Settings) -> None:
    direct_settings = test_settings.model_copy(update={"trusted_proxy_count": 0})
    limiter.reset()
    with TestClient(create_app(direct_settings)) as direct_client:
        for attempt in range(5):
            resp = direct_client.post(
                "/api/v1/contact",
                json=VALID_CONTACT,
                headers={"X-Forwarded-For": f"198.51.100.{attempt + 1}"},
            )
            assert resp.status_code == 200
        blocked = direct_client.post(
            "/api/v1/contact",
            json=VALID_CONTACT,
            headers={"X-Forwarded-For": "198.51.100.99"},
        )
        assert blocked.status_code == 429
    limiter.reset()


def test_contact_recaptcha_production_enforces_hostname(test_settings: Settings, mocker: MockerFixture) -> None:
    prod_settings = test_settings.model_copy(
        update={
            "environment": "production",
            "site_url": "https://acalmo.me",
            "resend_api_key": "re_test_123",
            "recaptcha_enabled": True,
            "recaptcha_secret_key": "secret",
            "recaptcha_required_score": 0.5,
        }
    )
    bad_host_resp = MagicMock()
    bad_host_resp.raise_for_status.return_value = None
    bad_host_resp.json.return_value = {
        "success": True,
        "score": 0.9,
        "action": "contact",
        "hostname": "evil.example",
    }
    good_host_resp = MagicMock()
    good_host_resp.raise_for_status.return_value = None
    good_host_resp.json.return_value = {
        "success": True,
        "score": 0.9,
        "action": "contact",
        "hostname": "acalmo.me",
    }
    resend_resp = MagicMock()
    resend_resp.raise_for_status.return_value = None
    mocker.patch.object(
        httpx.AsyncClient,
        "post",
        new_callable=AsyncMock,
        side_effect=[bad_host_resp, good_host_resp, resend_resp],
    )

    limiter.reset()
    with TestClient(create_app(prod_settings)) as prod_client:
        rejected = prod_client.post("/api/v1/contact", json=VALID_CONTACT)
        accepted = prod_client.post("/api/v1/contact", json=VALID_CONTACT)
    assert rejected.status_code == 400
    assert accepted.status_code == 200
    limiter.reset()


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": "Jane\r\nBcc: evil@example.com"},
        {"subject": "Hello\nInjected: header"},
        {"captcha_token": "x" * 4097},
        {"website": "x" * 257},
    ],
)
def test_contact_rejects_control_chars_and_oversized_fields(
    overrides: dict[str, str],
    client: TestClient,
) -> None:
    response = client.post("/api/v1/contact", json={**VALID_CONTACT, **overrides})
    assert response.status_code == 422


def test_request_body_exceeding_limit_returns_413_with_security_headers(test_settings: Settings) -> None:
    tight_settings = test_settings.model_copy(update={"max_request_body_bytes": 1024})
    limiter.reset()
    with TestClient(create_app(tight_settings)) as tight_client:
        oversized = {**VALID_CONTACT, "message": "A" * 2000}
        response = tight_client.post("/api/v1/contact", json=oversized)
    assert response.status_code == 413
    assert response.headers["x-content-type-options"] == "nosniff"
    limiter.reset()


def test_rate_limit_isolated_between_app_instances(test_settings: Settings) -> None:
    limited_settings = test_settings.model_copy(update={"rate_limit_enabled": True})
    unlimited_settings = test_settings.model_copy(update={"rate_limit_enabled": False})
    limiter.reset()

    with (
        TestClient(create_app(limited_settings)) as limited_a,
        TestClient(create_app(unlimited_settings)) as unlimited_b,
        TestClient(create_app(limited_settings)) as limited_c,
    ):
        headers = {"X-Forwarded-For": "203.0.113.55"}
        # App with rate_limit_enabled=False accepts >5 requests without affecting other apps.
        for _ in range(7):
            assert unlimited_b.post("/api/v1/contact", json=VALID_CONTACT, headers=headers).status_code == 200

        # App A still enforces its own 5/minute limit despite App B running concurrently.
        for _ in range(5):
            assert limited_a.post("/api/v1/contact", json=VALID_CONTACT, headers=headers).status_code == 200
        assert limited_a.post("/api/v1/contact", json=VALID_CONTACT, headers=headers).status_code == 429

        # App C has an independent namespace bucket and is not blocked by App A's quota.
        assert limited_c.post("/api/v1/contact", json=VALID_CONTACT, headers=headers).status_code == 200
    limiter.reset()
