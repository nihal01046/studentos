from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class SecurityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="security@college.edu",
            password="Password123!",
            role="student",
            plan="free",
        )
        self.client.force_authenticate(user=self.user)
        self.me_url = "/api/v1/auth/me/"

    def test_role_and_plan_are_not_writable(self):
        """
        Prove that sending role, plan, is_staff, or is_superuser in PATCH payload
        never modifies the user's role, plan, or permissions.
        """
        payload = {
            "role": "admin",
            "plan": "pro",
            "is_staff": True,
            "is_superuser": True,
            "first_name": "UpdatedName",
        }
        res = self.client.patch(self.me_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "UpdatedName")
        # Assert server-owned fields remain strictly unmutated
        self.assertEqual(self.user.role, "student")
        self.assertEqual(self.user.plan, "free")
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)

    def test_production_settings_requires_secure_secret_key(self):
        """Production settings must refuse missing or insecure dev SECRET_KEY."""
        import importlib
        import os
        from unittest.mock import patch
        from django.core.exceptions import ImproperlyConfigured

        with patch.dict(os.environ, {"DJANGO_SECRET_KEY": "", "ALLOWED_HOSTS": "example.com"}):
            with self.assertRaises(ImproperlyConfigured):
                import config.settings.prod as prod_mod
                importlib.reload(prod_mod)

        with patch.dict(
            os.environ,
            {"DJANGO_SECRET_KEY": "studentos-insecure-dev-secret-key-change-in-production"},
        ):
            with self.assertRaises(ImproperlyConfigured):
                import config.settings.prod as prod_mod
                importlib.reload(prod_mod)
