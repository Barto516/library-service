from django.test import TestCase
from django.urls import reverse
from rest_framework import status

from borrowings.tests.samples import (
    create_book,
    create_borrowing,
    create_user,
)


class BorrowingAdminTests(TestCase):
    def setUp(self):
        admin = create_user(
            "admin@example.com", is_staff=True, is_superuser=True
        )
        self.borrowing = create_borrowing(admin, create_book())
        self.client.force_login(admin)

    def test_borrowings_are_read_only(self):
        args = (self.borrowing.pk,)
        cases = (
            ("changelist", (), status.HTTP_200_OK),
            ("change", args, status.HTTP_200_OK),
            ("add", (), status.HTTP_403_FORBIDDEN),
            ("delete", args, status.HTTP_403_FORBIDDEN),
        )

        for page, page_args, expected_status in cases:
            with self.subTest(page=page):
                response = self.client.get(
                    reverse(
                        f"admin:borrowings_borrowing_{page}", args=page_args
                    )
                )

                self.assertEqual(response.status_code, expected_status)
