import traceback
from unittest.mock import patch

import requests
from django.test import SimpleTestCase, override_settings

from notifications.tasks import send_telegram_message
from notifications.telegram import TelegramError, send_message

TOKEN = "123456:secret-token"


@override_settings(TELEGRAM_BOT_TOKEN=TOKEN, TELEGRAM_CHAT_ID="-100200")
@patch("notifications.telegram.requests.post")
class SendMessageTests(SimpleTestCase):
    def test_message_is_sent_to_the_chat(self, post):
        send_message("Hello!")

        post.assert_called_once_with(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            json={"chat_id": "-100200", "text": "Hello!"},
            timeout=10,
        )

    def test_token_does_not_get_into_logs(self, post):
        response = requests.Response()
        response.status_code = 404
        response.url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        post.return_value = response

        with self.assertRaises(TelegramError) as context:
            send_message("Hello!")

        log = "".join(traceback.format_exception(context.exception))
        self.assertNotIn(TOKEN, log)

    def test_message_is_skipped_without_configuration(self, post):
        for missing in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
            with (
                self.subTest(missing=missing),
                self.settings(**{missing: ""}),
                self.assertLogs("notifications.telegram", level="WARNING"),
            ):
                send_message("Hello!")

        post.assert_not_called()


@patch("notifications.tasks.send_message")
class SendTelegramMessageTaskTests(SimpleTestCase):
    def test_task_sends_message(self, send):
        send_telegram_message.apply(args=("Hello!",))

        send.assert_called_once_with("Hello!")

    def test_task_is_repeated_after_an_error(self, send):
        send.side_effect = (TelegramError, TelegramError, None)

        result = send_telegram_message.apply(args=("Hello!",))

        self.assertEqual(send.call_count, 3)
        self.assertTrue(result.successful())
