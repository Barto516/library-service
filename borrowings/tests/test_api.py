from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from borrowings.models import Borrowing
from borrowings.tests.samples import (
    create_book,
    create_borrowing,
    create_user,
)

LIST_URL = reverse("borrowings:borrowing-list")


def detail_url(borrowing: Borrowing) -> str:
    return reverse("borrowings:borrowing-detail", args=(borrowing.pk,))


class BorrowingReadTests(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.borrowing = create_borrowing(self.user, create_book())

    def test_login_required(self):
        for url in (LIST_URL, detail_url(self.borrowing)):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertEqual(
                    response.status_code, status.HTTP_401_UNAUTHORIZED
                )

    def test_list_and_detail_show_book_info(self):
        self.client.force_authenticate(self.user)

        in_list = self.client.get(LIST_URL).data["results"]
        detail = self.client.get(detail_url(self.borrowing)).data

        self.assertEqual(in_list, [detail])
        self.assertEqual(detail["book"]["title"], "Dune")
        self.assertEqual(detail["user_email"], self.user.email)

    def test_number_of_queries_does_not_depend_on_borrowings(self):
        self.client.force_authenticate(self.user)
        for title in ("Solaris", "Hobbit"):
            create_borrowing(self.user, create_book(title=title))

        # One query counts the borrowings, the other one gets them
        with self.assertNumQueries(2):
            self.client.get(LIST_URL)
