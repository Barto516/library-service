from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from borrowings.tests.samples import (
    create_book,
    create_borrowing,
    create_user,
    days_from_today,
)


class BorrowingModelTests(TestCase):
    def setUp(self):
        self.user = create_user()
        self.book = create_book()

    def test_borrow_date_is_today(self):
        borrowing = create_borrowing(self.user, self.book)

        self.assertEqual(borrowing.borrow_date, timezone.localdate())
        self.assertIsNone(borrowing.actual_return_date)
        self.assertEqual(
            str(borrowing),
            "Dune by Frank Herbert borrowed by anna@example.com",
        )

    def test_database_rejects_wrong_dates(self):
        cases = (
            {"expected_return_date": days_from_today(0)},
            {"expected_return_date": days_from_today(-1)},
            {"actual_return_date": days_from_today(-1)},
        )

        for dates in cases:
            with (
                self.subTest(dates=dates),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                create_borrowing(self.user, self.book, **dates)

    def test_book_can_be_returned_on_the_same_day(self):
        borrowing = create_borrowing(
            self.user, self.book, actual_return_date=days_from_today(0)
        )

        self.assertIsNotNone(borrowing.pk)
