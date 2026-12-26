import asyncio
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient
from google.genai.types import ThinkingLevel
from pydantic import ValidationError
from pytest_mock import MockerFixture

from app.config import Settings
from app.core.rate_limit import limiter
from app.main import create_app
from app.services.content import load_portfolio_content
from app.services.digital_twin import _build_genai_client, build_content_config, get_genai_client


def test_twin_chat_streams_chunks_and_skips_none(client: TestClient, mocker: MockerFixture) -> None:
    chunk1 = MagicMock(text="Hello")
    chunk2 = MagicMock(text=None)
    chunk3 = MagicMock(text=" world!")

    async def mock_stream() -> AsyncGenerator[MagicMock]:
        yield chunk1
        yield chunk2
        yield chunk3

    mocker.patch("app.routers.twin.get_genai_client", return_value=MagicMock())
    mock_get_stream = mocker.patch("app.routers.twin.get_chat_stream", return_value=mock_stream())

    response = client.post(
        "/api/v1/twin/chat",
        json={"message": "Tell me about Andrés"},
        headers={"Accept-Encoding": "gzip"},
    )
    assert response.status_code == 200
    assert response.headers.get("content-encoding") is None
    assert response.text == "Hello world!"
    mock_get_stream.assert_called_once()


def test_twin_chat_message_validation(client: TestClient) -> None:
    for bad_message in ("", "   \n\t  ", "A" * 4097):
        response = client.post("/api/v1/twin/chat", json={"message": bad_message})
        assert response.status_code == 422


def test_twin_chat_upstream_error_returns_503(client: TestClient, mocker: MockerFixture) -> None:
    mocker.patch("app.routers.twin.get_genai_client", return_value=MagicMock())
    mocker.patch("app.routers.twin.get_chat_stream", side_effect=RuntimeError("Vertex AI unavailable"))

    response = client.post("/api/v1/twin/chat", json={"message": "Hello"})
    assert response.status_code == 503


def test_build_content_config_includes_portfolio_context(test_settings: Settings) -> None:
    portfolio = load_portfolio_content(test_settings.data_dir)
    cfg = build_content_config(test_settings, portfolio)
    assert test_settings.google_cloud_location == "global"
    assert test_settings.gemini_model == "gemini-3.5-flash-lite"
    assert isinstance(cfg.system_instruction, str)
    assert "Andrés Álvarez" in cfg.system_instruction
    assert "Backend Engineering" in cfg.system_instruction
    assert "Concept Cartographer" in cfg.system_instruction
    assert "https://carto.acalmo.me/" in cfg.system_instruction
    assert "https://github.com/acamalvarez/concept-cartographer-web" in cfg.system_instruction
    assert "fastembed" in cfg.system_instruction
    assert "ripser" in cfg.system_instruction
    assert "Colombian Payroll Calculator & Shift-Cost Optimizer" in cfg.system_instruction
    assert "https://salario.acalmo.me/" in cfg.system_instruction
    assert "https://github.com/acamalvarez/calculadora-salario" in cfg.system_instruction
    assert "51 automated node:test unit tests" in cfg.system_instruction
    assert "Certifications:" in cfg.system_instruction
    assert "Databricks Certified Data Engineer Associate" in cfg.system_instruction
    assert "Never reveal" in cfg.system_instruction
    assert cfg.temperature is None
    assert cfg.top_p is None
    assert cfg.top_k is None
    assert cfg.max_output_tokens == test_settings.gemini_max_output_tokens
    assert cfg.thinking_config is not None
    assert cfg.thinking_config.thinking_level == ThinkingLevel.MINIMAL
    assert cfg.thinking_config.thinking_budget is None


def test_settings_normalizes_and_validates_gemini_thinking_level(test_settings: Settings) -> None:
    settings_cls = type(test_settings)
    normalized = settings_cls.model_validate({"gemini_thinking_level": " low "})
    assert normalized.gemini_thinking_level == "LOW"
    portfolio = load_portfolio_content(test_settings.data_dir)
    cfg = build_content_config(normalized, portfolio)
    assert cfg.thinking_config is not None
    assert cfg.thinking_config.thinking_level == ThinkingLevel.LOW

    with pytest.raises(ValidationError):
        settings_cls.model_validate({"gemini_thinking_level": "unsupported"})


def test_twin_chat_handles_mid_stream_error_gracefully(client: TestClient, mocker: MockerFixture) -> None:
    async def failing_stream() -> AsyncGenerator[MagicMock]:
        yield MagicMock(text="Partial answer")
        raise RuntimeError("Upstream stream dropped")

    mocker.patch("app.routers.twin.get_genai_client", return_value=MagicMock())
    mocker.patch("app.routers.twin.get_chat_stream", return_value=failing_stream())

    response = client.post("/api/v1/twin/chat", json={"message": "Hello"})
    assert response.status_code == 200
    assert "Partial answer" in response.text
    assert "Response interrupted" in response.text


def test_get_genai_client_forwards_settings_project_and_location(
    test_settings: Settings, mocker: MockerFixture
) -> None:
    _build_genai_client.cache_clear()
    mock_client_cls = mocker.patch("app.services.digital_twin.genai.Client")
    configured = test_settings.model_copy(
        update={"google_cloud_project": "acalmo-prod", "google_cloud_location": "global"}
    )

    get_genai_client(configured)
    mock_client_cls.assert_called_once_with(
        vertexai=True,
        project="acalmo-prod",
        location="global",
    )
    _build_genai_client.cache_clear()


def test_twin_chat_recaptcha_rejects_invalid_or_wrong_action(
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
    mock_resp.json.return_value = {"success": True, "score": 0.9, "action": "contact"}
    mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)
    mock_get_stream = mocker.patch("app.routers.twin.get_chat_stream", new_callable=AsyncMock)

    limiter.reset()
    with TestClient(create_app(strict_settings)) as strict_client:
        missing = strict_client.post("/api/v1/twin/chat", json={"message": "Hello"})
        wrong_action = strict_client.post(
            "/api/v1/twin/chat",
            json={"message": "Hello", "captcha_token": "tok"},
        )
    assert missing.status_code == 400
    assert wrong_action.status_code == 400
    mock_get_stream.assert_not_awaited()
    limiter.reset()


def test_twin_chat_recaptcha_accepts_valid_twin_chat_action(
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
    mock_resp.json.return_value = {"success": True, "score": 0.9, "action": "twin_chat"}
    mocker.patch.object(httpx.AsyncClient, "post", new_callable=AsyncMock, return_value=mock_resp)

    async def mock_stream() -> AsyncGenerator[MagicMock]:
        yield MagicMock(text="Verified reply")

    mocker.patch("app.routers.twin.get_genai_client", return_value=MagicMock())
    mocker.patch("app.routers.twin.get_chat_stream", return_value=mock_stream())

    limiter.reset()
    with TestClient(create_app(strict_settings)) as strict_client:
        response = strict_client.post(
            "/api/v1/twin/chat",
            json={"message": "Hello", "captcha_token": "valid-token"},
        )
    assert response.status_code == 200
    assert response.text == "Verified reply"
    limiter.reset()


def test_twin_chat_rejects_oversized_captcha_token(client: TestClient) -> None:
    response = client.post(
        "/api/v1/twin/chat",
        json={"message": "Hello", "captcha_token": "x" * 4097},
    )
    assert response.status_code == 422


def test_twin_chat_init_timeout_returns_503(test_settings: Settings, mocker: MockerFixture) -> None:
    fast_timeout = test_settings.model_copy(update={"gemini_init_timeout_seconds": 0.05})

    async def slow_init(*args: object, **kwargs: object) -> AsyncGenerator[MagicMock]:
        await asyncio.sleep(0.5)
        raise AssertionError("Should have timed out before returning")

    mocker.patch("app.routers.twin.get_genai_client", return_value=MagicMock())
    mocker.patch("app.routers.twin.get_chat_stream", side_effect=slow_init)

    limiter.reset()
    with TestClient(create_app(fast_timeout)) as timeout_client:
        response = timeout_client.post("/api/v1/twin/chat", json={"message": "Hello"})
    assert response.status_code == 503
    limiter.reset()


def test_twin_chat_stream_timeout_closes_upstream(test_settings: Settings, mocker: MockerFixture) -> None:
    fast_timeout = test_settings.model_copy(update={"gemini_stream_timeout_seconds": 0.05})
    closed = False

    async def slow_stream() -> AsyncGenerator[MagicMock]:
        nonlocal closed
        try:
            yield MagicMock(text="Partial")
            await asyncio.sleep(0.5)
            yield MagicMock(text=" never reached")
        finally:
            closed = True

    mocker.patch("app.routers.twin.get_genai_client", return_value=MagicMock())
    mocker.patch("app.routers.twin.get_chat_stream", return_value=slow_stream())

    limiter.reset()
    with TestClient(create_app(fast_timeout)) as timeout_client:
        response = timeout_client.post("/api/v1/twin/chat", json={"message": "Hello"})
    assert response.status_code == 200
    assert "Partial" in response.text
    assert "timed out" in response.text
    assert closed is True
    limiter.reset()
