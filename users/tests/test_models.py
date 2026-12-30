from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class UserManagerTests(TestCase):
    def test_create_user_with_email(self):
        user = User.objects.create_user("Anna@Example.com", "test-pass-123")

        self.assertEqual(user.email, "anna@example.com")
        self.assertTrue(user.check_password("test-pass-123"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_email_is_required(self):
        with self.assertRaises(ValueError):
            User.objects.create_user("", "test-pass-123")

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            "admin@example.com", "test-pass-123"
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_superuser_must_have_all_permissions(self):
        for field in ("is_staff", "is_superuser"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                User.objects.create_superuser(
                    "admin@example.com", "test-pass-123", **{field: False}
                )
