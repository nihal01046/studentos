from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class AuthTests(TestCase):
    def setUp(self):
        cache.clear()  # Section E Bug 10: clear cache so throttles don't leak
        self.client = APIClient()
        self.register_url = "/api/v1/auth/register/"
        self.login_url = "/api/v1/auth/login/"
        self.logout_url = "/api/v1/auth/logout/"
        self.me_url = "/api/v1/auth/me/"

    def test_register_happy_path(self):
        payload = {
            "email": "student@college.edu",
            "password": "SecurePassword123!",
            "password_confirm": "SecurePassword123!",
            "first_name": "Aarav",
            "last_name": "Nair",
        }
        res = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["user"]["email"], "student@college.edu")

        user = User.objects.get(email="student@college.edu")
        self.assertFalse(user.is_email_verified)
        self.assertTrue(hasattr(user, "profile"))  # Auto-created profile

    def test_duplicate_email_returns_validation_error(self):
        User.objects.create_user(email="duplicate@college.edu", password="Password123!")
        payload = {
            "email": "duplicate@college.edu",
            "password": "AnotherPassword123!",
            "password_confirm": "AnotherPassword123!",
            "first_name": "Test",
            "last_name": "Student",
        }
        res = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(res.data["success"])
        self.assertEqual(res.data["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("email", res.data["error"]["details"])

    def test_password_mismatch_returns_validation_error(self):
        payload = {
            "email": "new@college.edu",
            "password": "Password123!",
            "password_confirm": "MismatchPassword!",
            "first_name": "Test",
            "last_name": "Student",
        }
        res = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password_confirm", res.data["error"]["details"])

    def test_login_happy_path(self):
        user = User.objects.create_user(email="login@college.edu", password="Password123!")
        payload = {"email": "login@college.edu", "password": "Password123!"}
        res = self.client.post(self.login_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["user"]["email"], "login@college.edu")

    def test_login_invalid_credentials_generic_error(self):
        User.objects.create_user(email="exists@college.edu", password="Password123!")
        # Non-existent user
        res = self.client.post(self.login_url, {"email": "nobody@college.edu", "password": "Pass!"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        # Wrong password for existing user
        res2 = self.client.post(self.login_url, {"email": "exists@college.edu", "password": "WrongPassword"})
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)
        # Message should be identical to prevent enumeration
        self.assertEqual(res.data["error"]["message"], res2.data["error"]["message"])

    def test_sixth_login_attempt_returns_429(self):
        # 5 allowed per minute, 6th must return 429 RATE_LIMITED
        cache.clear()
        for i in range(5):
            res = self.client.post(self.login_url, {"email": "wrong@college.edu", "password": "wrong"})
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        res_6th = self.client.post(self.login_url, {"email": "wrong@college.edu", "password": "wrong"})
        self.assertEqual(res_6th.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res_6th.data["error"]["code"], "RATE_LIMITED")

    def test_logout(self):
        user = User.objects.create_user(email="logout@college.edu", password="Password123!")
        self.client.force_authenticate(user=user)
        res = self.client.post(self.logout_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
