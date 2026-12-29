from django.urls import reverse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APITestCase

from borrowings.models import Borrowing
from borrowings.serializers import BorrowingCreateSerializer
from borrowings.tests.samples import (
    create_book,
    create_borrowing,
    create_user,
    days_from_today,
)

LIST_URL = reverse("borrowings:borrowing-list")


def detail_url(borrowing: Borrowing) -> str:
    return reverse("borrowings:borrowing-detail", args=(borrowing.pk,))


def return_url(borrowing: Borrowing) -> str:
    return reverse("borrowings:borrowing-return-book", args=(borrowing.pk,))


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


class BorrowingCreateTests(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.book = create_book(inventory=1)
        self.client.force_authenticate(self.user)

    def borrow(self, days: int = 7, **data):
        return self.client.post(
            LIST_URL,
            {
                "book": self.book.pk,
                "expected_return_date": days_from_today(days),
                **data,
            },
        )

    def test_borrow_book(self):
        response = self.borrow()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        borrowing = Borrowing.objects.get(pk=response.data["id"])
        self.assertEqual(borrowing.user, self.user)
        self.assertEqual(borrowing.book, self.book)

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 0)

    def test_user_cannot_borrow_for_someone_else(self):
        other_user = create_user("jan@example.com")

        self.borrow(user=other_user.pk)

        self.assertEqual(Borrowing.objects.get().user, self.user)

    def test_login_required(self):
        self.client.force_authenticate(None)

        response = self.borrow()

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unavailable_book_cannot_be_borrowed(self):
        self.borrow()

        response = self.borrow()

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("book", response.data)
        self.assertEqual(Borrowing.objects.count(), 1)

    def test_all_mistakes_are_reported_at_once(self):
        self.borrow()

        response = self.borrow(days=-1)

        self.assertEqual(set(response.data), {"book", "expected_return_date"})

    def test_last_copy_borrowed_by_someone_else_in_the_meantime(self):
        serializer = BorrowingCreateSerializer(
            data={
                "book": self.book.pk,
                "expected_return_date": days_from_today(7),
            }
        )
        serializer.is_valid(raise_exception=True)
        self.borrow()

        with self.assertRaises(ValidationError):
            serializer.save(user=self.user)

        self.assertEqual(Borrowing.objects.count(), 1)
        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 0)

    def test_return_date_must_be_later_than_today(self):
        for days in (0, -1):
            with self.subTest(days=days):
                response = self.borrow(days)

                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST
                )
                self.assertIn("expected_return_date", response.data)

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 1)


class BorrowingReturnTests(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.book = create_book(inventory=0)
        self.borrowing = create_borrowing(self.user, self.book)

    def test_return_book_only_once(self):
        self.client.force_authenticate(self.user)

        first = self.client.post(return_url(self.borrowing))
        second = self.client.post(return_url(self.borrowing))

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(
            first.data["actual_return_date"], days_from_today(0).isoformat()
        )
        self.assertEqual(first.data["book"]["inventory"], 1)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 1)

    def test_return_requires_post(self):
        self.client.force_authenticate(self.user)

        response = self.client.get(return_url(self.borrowing))

        self.assertEqual(
            response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )

    def test_only_owner_or_admin_can_return(self):
        cases = (
            (None, status.HTTP_401_UNAUTHORIZED),
            (create_user("jan@example.com"), status.HTTP_404_NOT_FOUND),
            (
                create_user("admin@example.com", is_staff=True),
                status.HTTP_200_OK,
            ),
        )

        for user, expected_status in cases:
            with self.subTest(user=user):
                self.client.force_authenticate(user)

                response = self.client.post(return_url(self.borrowing))

                self.assertEqual(response.status_code, expected_status)
