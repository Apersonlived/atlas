"""Free notification channel adapters (ntfy and Telegram)."""

from typing import Any

import httpx

from app.core.config import Settings
from app.models.enums import NotificationChannel


class NotificationDeliveryError(Exception):
    """Raised when the outbound channel rejects or misses a message."""


class NotificationNotConfiguredError(NotificationDeliveryError):
    """Raised when server-level credentials for a channel are missing."""


def effective_destination(row: Any, config: Settings) -> str | None:
    """Return the account destination, falling back to optional env defaults."""

    if row.destination:
        return row.destination
    if row.channel == NotificationChannel.NTFY:
        return (config.ntfy_topic or "").strip() or None
    return (config.telegram_chat_id or "").strip() or None


async def send_ntfy(
    destination: str,
    message: str,
    *,
    server: str,
    timeout: float,
) -> None:
    """Publish a generic notification to an ntfy topic."""

    url = server.rstrip("/")
    payload = {"topic": destination, "title": "ATLAS", "message": message}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
    except httpx.HTTPError:
        raise NotificationDeliveryError("Could not reach ntfy.") from None
    if response.status_code >= 400:
        raise NotificationDeliveryError("ntfy rejected the notification.")


async def send_telegram(
    destination: str,
    message: str,
    *,
    bot_token: str | None,
    timeout: float,
) -> None:
    """Send a generic Telegram message through the configured bot."""

    if not bot_token:
        raise NotificationNotConfiguredError("Telegram is not configured.")
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": destination,
        "text": message,
        "disable_web_page_preview": True,
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
    except httpx.HTTPError:
        raise NotificationDeliveryError("Could not reach Telegram.") from None
    if response.status_code >= 400:
        raise NotificationDeliveryError("Telegram rejected the notification.")


async def deliver(row: Any, config: Settings, message: str) -> None:
    """Deliver one generic message through the account's chosen channel."""

    destination = effective_destination(row, config)
    if not destination:
        raise NotificationNotConfiguredError("Destination is not configured.")
    if row.channel == NotificationChannel.NTFY:
        await send_ntfy(
            destination,
            message,
            server=config.ntfy_server,
            timeout=config.notification_send_timeout_seconds,
        )
        return
    await send_telegram(
        destination,
        message,
        bot_token=config.telegram_bot_token,
        timeout=config.notification_send_timeout_seconds,
    )
