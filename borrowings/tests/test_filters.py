from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from borrowings.tests.samples import (
    create_book,
    create_borrowing,
    create_user,
    days_from_today,
)

LIST_URL = reverse("borrowings:borrowing-list")


class BorrowingFilterTests(APITestCase):
    def setUp(self):
        self.anna = create_user("anna@example.com")
        self.jan = create_user("jan@example.com")
        self.admin = create_user("admin@example.com", is_staff=True)

        book = create_book()
        self.active = create_borrowing(self.anna, book)
        self.returned = create_borrowing(
            self.anna, book, actual_return_date=days_from_today(0)
        )
        self.jan_active = create_borrowing(self.jan, book)

    def get_ids(self, user, **params) -> set[int]:
        self.client.force_authenticate(user)
        response = self.client.get(LIST_URL, params)
        return {borrowing["id"] for borrowing in response.data["results"]}

    def test_user_sees_only_own_borrowings(self):
        self.assertEqual(
            self.get_ids(self.anna), {self.active.pk, self.returned.pk}
        )
        self.assertEqual(self.get_ids(self.jan), {self.jan_active.pk})
        self.assertEqual(self.get_ids(self.anna, user_id=self.jan.pk), set())

        self.client.force_authenticate(self.anna)
        response = self.client.get(
            reverse("borrowings:borrowing-detail", args=(self.jan_active.pk,))
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_sees_all_or_one_user(self):
        self.assertEqual(
            self.get_ids(self.admin),
            {self.active.pk, self.returned.pk, self.jan_active.pk},
        )
        self.assertEqual(
            self.get_ids(self.admin, user_id=self.jan.pk),
            {self.jan_active.pk},
        )

    def test_filter_by_activity(self):
        self.assertEqual(
            self.get_ids(self.anna, is_active="true"), {self.active.pk}
        )
        self.assertEqual(
            self.get_ids(self.anna, is_active="false"), {self.returned.pk}
        )

    def test_filters_work_together(self):
        self.assertEqual(
            self.get_ids(self.admin, user_id=self.anna.pk, is_active="true"),
            {self.active.pk},
        )

    def test_wrong_user_id(self):
        self.client.force_authenticate(self.admin)

        response = self.client.get(LIST_URL, {"user_id": "anna"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
