import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10


class TelegramError(Exception):
    """The message was not delivered."""


def send_message(text: str) -> None:
    """Send the text to the chat of library administrators."""
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        logger.warning("Telegram is not configured, the message was skipped.")
        return

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"
            "/sendMessage",
            json={"chat_id": settings.TELEGRAM_CHAT_ID, "text": text},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        # The original error contains the URL with the secret bot token,
        # so it must not get into the logs
        raise TelegramError(
            f"Telegram did not accept the message: {type(error).__name__}"
        ) from None
