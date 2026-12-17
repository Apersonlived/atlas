"""Mocked outbound adapter tests for ntfy and Telegram."""

from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from app.core.config import Settings
from app.models.enums import NotificationChannel
from app.services import notification_adapters
from app.services.notification_adapters import (
    NotificationDeliveryError,
    NotificationNotConfiguredError,
    deliver,
    effective_destination,
    send_ntfy,
    send_telegram,
)

pytestmark = pytest.mark.anyio


class _FakeResponse:
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code


class _FakeAsyncClient:
    calls: list[dict[str, Any]] = []
    timeouts: list[float] = []
    status_code = 200
    error: Exception | None = None

    def __init__(self, *, timeout: float) -> None:
        self.timeouts.append(timeout)

    async def __aenter__(self) -> "_FakeAsyncClient":
        return self

    async def __aexit__(self, *args: object) -> bool:
        return False

    async def post(
        self, url: str, json: dict[str, Any]
    ) -> _FakeResponse:
        self.calls.append({"url": url, "json": json})
        if self.error is not None:
            raise self.error
        return _FakeResponse(self.status_code)


def _install_fake(
    monkeypatch: pytest.MonkeyPatch,
    *,
    status_code: int = 200,
    error: Exception | None = None,
) -> type[_FakeAsyncClient]:
    _FakeAsyncClient.calls = []
    _FakeAsyncClient.timeouts = []
    _FakeAsyncClient.status_code = status_code
    _FakeAsyncClient.error = error
    monkeypatch.setattr(
        notification_adapters.httpx, "AsyncClient", _FakeAsyncClient
    )
    return _FakeAsyncClient


def _config(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "environment": "test",
        "database_url": "postgresql+psycopg://atlas:change-me@localhost:5432/atlas_test",
        "session_secret": "test-session-secret-value",
        "calendar_feed_secret": "test-calendar-feed-secret-value",
        "notification_dispatch_secret": "test-notification-dispatch-secret",
        "ntfy_server": "https://ntfy.test",
        "notification_send_timeout_seconds": 1,
    }
    values.update(overrides)
    return Settings(**values)


async def test_send_ntfy_posts_generic_json_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install_fake(monkeypatch)

    await send_ntfy(
        "atlas-topic",
        "Generic message",
        server="https://ntfy.test/",
        timeout=3.5,
    )

    assert fake.timeouts == [3.5]
    assert fake.calls == [
        {
            "url": "https://ntfy.test",
            "json": {
                "topic": "atlas-topic",
                "title": "ATLAS",
                "message": "Generic message",
            },
        }
    ]


async def test_send_ntfy_wraps_http_and_network_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch, status_code=500)
    with pytest.raises(NotificationDeliveryError):
        await send_ntfy(
            "topic", "message", server="https://ntfy.test", timeout=1
        )

    _install_fake(monkeypatch, error=httpx.ConnectError("down"))
    with pytest.raises(NotificationDeliveryError):
        await send_ntfy(
            "topic", "message", server="https://ntfy.test", timeout=1
        )


async def test_send_telegram_posts_to_bot_endpoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install_fake(monkeypatch)

    await send_telegram(
        "@atlas_test",
        "Generic message",
        bot_token="123:abc",
        timeout=2.5,
    )

    assert fake.timeouts == [2.5]
    assert fake.calls == [
        {
            "url": "https://api.telegram.org/bot123:abc/sendMessage",
            "json": {
                "chat_id": "@atlas_test",
                "text": "Generic message",
                "disable_web_page_preview": True,
            },
        }
    ]


async def test_send_telegram_failures_and_missing_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install_fake(monkeypatch)
    with pytest.raises(NotificationNotConfiguredError):
        await send_telegram(
            "@atlas_test", "message", bot_token=None, timeout=1
        )
    assert fake.calls == []

    _install_fake(monkeypatch, status_code=400)
    with pytest.raises(NotificationDeliveryError):
        await send_telegram(
            "@atlas_test", "message", bot_token="123:abc", timeout=1
        )

    _install_fake(monkeypatch, error=httpx.ConnectError("down"))
    with pytest.raises(NotificationDeliveryError):
        await send_telegram(
            "@atlas_test", "message", bot_token="123:abc", timeout=1
        )


async def test_deliver_routes_to_channel_and_requires_destination(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[dict[str, Any]] = []

    async def fake_send_ntfy(
        destination: str,
        message: str,
        *,
        server: str,
        timeout: float,
    ) -> None:
        sent.append(
            {
                "channel": "ntfy",
                "destination": destination,
                "message": message,
                "server": server,
            }
        )

    async def fake_send_telegram(
        destination: str,
        message: str,
        *,
        bot_token: str | None,
        timeout: float,
    ) -> None:
        sent.append(
            {
                "channel": "telegram",
                "destination": destination,
                "message": message,
                "bot_token": bot_token,
            }
        )

    monkeypatch.setattr(notification_adapters, "send_ntfy", fake_send_ntfy)
    monkeypatch.setattr(
        notification_adapters, "send_telegram", fake_send_telegram
    )
    config = _config(
        ntfy_topic="env-topic",
        telegram_bot_token="123:abc",
    )

    await deliver(
        SimpleNamespace(
            channel=NotificationChannel.NTFY, destination="row-topic"
        ),
        config,
        "One",
    )
    await deliver(
        SimpleNamespace(
            channel=NotificationChannel.NTFY, destination=None
        ),
        config,
        "Two",
    )
    await deliver(
        SimpleNamespace(
            channel=NotificationChannel.TELEGRAM, destination="@chat"
        ),
        config,
        "Three",
    )
    assert sent == [
        {
            "channel": "ntfy",
            "destination": "row-topic",
            "message": "One",
            "server": "https://ntfy.test",
        },
        {
            "channel": "ntfy",
            "destination": "env-topic",
            "message": "Two",
            "server": "https://ntfy.test",
        },
        {
            "channel": "telegram",
            "destination": "@chat",
            "message": "Three",
            "bot_token": "123:abc",
        },
    ]

    no_destination = _config(ntfy_topic=None, telegram_chat_id=None)
    with pytest.raises(NotificationNotConfiguredError):
        await deliver(
            SimpleNamespace(
                channel=NotificationChannel.NTFY, destination=None
            ),
            no_destination,
            "Four",
        )


def test_effective_destination_prefers_account_value_and_env_fallback() -> None:
    config = _config(
        ntfy_topic="env-topic",
        telegram_chat_id="env-chat",
    )
    assert (
        effective_destination(
            SimpleNamespace(
                channel=NotificationChannel.NTFY, destination="row-topic"
            ),
            config,
        )
        == "row-topic"
    )
    assert (
        effective_destination(
            SimpleNamespace(
                channel=NotificationChannel.NTFY, destination=None
            ),
            config,
        )
        == "env-topic"
    )
    assert (
        effective_destination(
            SimpleNamespace(
                channel=NotificationChannel.TELEGRAM, destination=None
            ),
            config,
        )
        == "env-chat"
    )
    blank = _config(ntfy_topic="   ", telegram_chat_id="")
    assert (
        effective_destination(
            SimpleNamespace(
                channel=NotificationChannel.NTFY, destination=None
            ),
            blank,
        )
        is None
    )
    assert (
        effective_destination(
            SimpleNamespace(
                channel=NotificationChannel.TELEGRAM, destination=None
            ),
            blank,
        )
        is None
    )
