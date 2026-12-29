from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from borrowings.models import Borrowing
from borrowings.tests.samples import (
    create_book,
    create_user,
    days_from_today,
)


@patch("borrowings.views.send_telegram_message.delay")
class NewBorrowingNotificationTests(APITestCase):
    def setUp(self):
        self.book = create_book(inventory=1)
        self.client.force_authenticate(create_user())

    def borrow(self):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(
                reverse("borrowings:borrowing-list"),
                {
                    "book": self.book.pk,
                    "expected_return_date": days_from_today(7),
                },
            )

    def test_admins_are_notified(self, send_message):
        response = self.borrow()

        send_message.assert_called_once()
        text = send_message.call_args.args[0]
        for detail in (
            f"Borrowing id: {response.data['id']}",
            "Dune by Frank Herbert",
            "anna@example.com",
            f"Expected return date: {days_from_today(7)}",
        ):
            self.assertIn(detail, text)

    def test_failed_borrowing_is_not_announced(self, send_message):
        self.borrow()
        self.borrow()

        send_message.assert_called_once()

    def test_problem_with_queue_does_not_break_borrowing(self, send_message):
        send_message.side_effect = ConnectionError

        with self.assertLogs("django.test", level="ERROR"):
            response = self.borrow()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Borrowing.objects.count(), 1)
