from celery import shared_task

from notifications.telegram import TelegramError, send_message


# Telegram allows 20 messages per minute in one group
@shared_task(
    autoretry_for=(TelegramError,),
    retry_backoff=True,
    max_retries=5,
    rate_limit="20/m",
)
def send_telegram_message(text: str) -> None:
    send_message(text)
