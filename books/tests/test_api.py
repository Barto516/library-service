from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from books.models import Book
from borrowings.tests.samples import create_borrowing

User = get_user_model()

LIST_URL = reverse("books:book-list")

DATA = {
    "title": "Dune",
    "author": "Frank Herbert",
    "cover": "HARD",
    "inventory": 3,
    "daily_fee": "1.50",
}


def detail_url(book: Book) -> str:
    return reverse("books:book-detail", args=(book.pk,))


class BookPermissionTests(APITestCase):
    def setUp(self):
        self.book = Book.objects.create(**DATA)

    def test_everyone_can_see_books(self):
        response = self.client.get(LIST_URL)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["results"], [{"id": self.book.pk, **DATA}]
        )

        response = self.client.get(detail_url(self.book))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Dune")

    def test_only_admin_can_change_books(self):
        user = User.objects.create(email="anna@example.com")
        cases = (
            (None, status.HTTP_401_UNAUTHORIZED),
            (user, status.HTTP_403_FORBIDDEN),
        )

        for logged_user, expected_status in cases:
            self.client.force_authenticate(logged_user)
            responses = {
                "create": self.client.post(LIST_URL, DATA),
                "put": self.client.put(detail_url(self.book), DATA),
                "patch": self.client.patch(detail_url(self.book), {}),
                "delete": self.client.delete(detail_url(self.book)),
            }

            for name, response in responses.items():
                with self.subTest(user=logged_user, action=name):
                    self.assertEqual(response.status_code, expected_status)

        self.assertEqual(Book.objects.count(), 1)


class AdminBookTests(APITestCase):
    def setUp(self):
        admin = User.objects.create(email="admin@example.com", is_staff=True)
        self.client.force_authenticate(admin)

    def test_create_book(self):
        response = self.client.post(LIST_URL, DATA)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(str(Book.objects.get()), "Dune by Frank Herbert")

    def test_update_inventory(self):
        book = Book.objects.create(**DATA)

        response = self.client.patch(detail_url(book), {"inventory": 10})

        book.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(book.inventory, 10)

    def test_delete_book(self):
        book = Book.objects.create(**DATA)

        response = self.client.delete(detail_url(book))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Book.objects.exists())

    def test_book_with_borrowings_cannot_be_deleted(self):
        book = Book.objects.create(**DATA)
        create_borrowing(User.objects.get(), book)

        response = self.client.delete(detail_url(book))

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Book.objects.exists())

    def test_wrong_data_is_rejected(self):
        cases = {"inventory": -1, "daily_fee": "-0.01", "cover": "PAPER"}

        for field, value in cases.items():
            with self.subTest(field=field):
                response = self.client.post(LIST_URL, {**DATA, field: value})

                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST
                )
                self.assertIn(field, response.data)

    def test_the_same_book_cannot_be_added_twice(self):
        Book.objects.create(**DATA)

        same = self.client.post(LIST_URL, DATA)
        other_cover = self.client.post(LIST_URL, {**DATA, "cover": "SOFT"})

        self.assertEqual(same.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(other_cover.status_code, status.HTTP_201_CREATED)
