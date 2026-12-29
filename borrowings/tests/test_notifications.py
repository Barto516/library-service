from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from borrowings.models import Borrowing
from borrowings.tasks import check_overdue_borrowings
from borrowings.tests.samples import (
    create_book,
    create_borrowing,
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


@patch("borrowings.tasks.send_telegram_message.delay")
class OverdueBorrowingsTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.book = create_book()

    def create_old_borrowing(self, days_left: int, **params) -> Borrowing:
        return create_borrowing(
            self.user,
            self.book,
            borrow_date=days_from_today(-10),
            expected_return_date=days_from_today(days_left),
            **params,
        )

    def test_every_overdue_borrowing_has_own_message(self, send_message):
        late = self.create_old_borrowing(days_left=-3)
        today = self.create_old_borrowing(days_left=0)

        check_overdue_borrowings()

        messages = [call.args[0] for call in send_message.call_args_list]
        self.assertEqual(len(messages), 2)
        for borrowing, days in ((late, 3), (today, 0)):
            self.assertTrue(
                any(
                    f"Borrowing id: {borrowing.id}\n" in message
                    and f"Days overdue: {days}" in message
                    for message in messages
                )
            )

    def test_nothing_is_overdue(self, send_message):
        self.create_old_borrowing(days_left=1)
        self.create_old_borrowing(
            days_left=-3, actual_return_date=days_from_today(0)
        )

        check_overdue_borrowings()

        send_message.assert_called_once_with("No borrowings overdue today!")
