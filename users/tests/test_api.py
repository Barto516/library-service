from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()

CREATE_URL = reverse("users:create")
MANAGE_URL = reverse("users:manage")
TOKEN_URL = reverse("users:token")
REFRESH_URL = reverse("users:token-refresh")

PASSWORD = "test-pass-123"


class RegistrationTests(APITestCase):
    def register(self, **data):
        payload = {
            "email": "anna@example.com",
            "password": PASSWORD,
            "first_name": "Anna",
            "last_name": "Nowak",
        }
        return self.client.post(CREATE_URL, {**payload, **data})

    def test_register(self):
        response = self.register()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)

        user = User.objects.get(pk=response.data["id"])
        self.assertEqual(user.email, "anna@example.com")
        self.assertTrue(user.check_password(PASSWORD))

    def test_user_cannot_register_as_admin(self):
        response = self.register(is_staff=True)

        self.assertFalse(response.data["is_staff"])
        self.assertFalse(User.objects.get().is_staff)

    def test_email_must_be_unique(self):
        self.register()
        response = self.register(email="ANNA@example.com")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_weak_password_is_rejected(self):
        for password in ("abc", "password", "12345678901", "anna@example"):
            with self.subTest(password=password):
                response = self.register(password=password)

                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST
                )
                self.assertIn("password", response.data)


class TokenTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("anna@example.com", PASSWORD)

    def get_tokens(self):
        return self.client.post(
            TOKEN_URL, {"email": self.user.email, "password": PASSWORD}
        ).data

    def test_token_is_sent_in_authorize_header(self):
        token = self.get_tokens()["access"]

        response = self.client.get(
            MANAGE_URL, headers={"Authorize": f"Bearer {token}"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.user.email)

    def test_authorization_header_is_not_used(self):
        token = self.get_tokens()["access"]

        response = self.client.get(
            MANAGE_URL, headers={"Authorization": f"Bearer {token}"}
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_wrong_password(self):
        response = self.client.post(
            TOKEN_URL, {"email": self.user.email, "password": "wrong"}
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token(self):
        response = self.client.post(
            REFRESH_URL, {"refresh": self.get_tokens()["refresh"]}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_old_token_does_not_work_after_password_change(self):
        token = self.get_tokens()["access"]
        self.user.set_password("new-pass-456")
        self.user.save()

        response = self.client.get(
            MANAGE_URL, headers={"Authorize": f"Bearer {token}"}
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ProfileTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("anna@example.com", PASSWORD)

    def test_login_required(self):
        response = self.client.get(MANAGE_URL)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_profile(self):
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            MANAGE_URL,
            {"first_name": "Anna", "password": "new-pass-456"},
        )

        self.user.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.user.first_name, "Anna")
        self.assertTrue(self.user.check_password("new-pass-456"))

    def test_user_cannot_become_admin(self):
        self.client.force_authenticate(self.user)

        self.client.patch(MANAGE_URL, {"is_staff": True})

        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)
