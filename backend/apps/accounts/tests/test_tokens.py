from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerificationToken, PasswordResetToken
from apps.accounts.services import (
    create_email_verification_token,
    create_password_reset_token,
    hash_token,
)

User = get_user_model()


class TokenTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(email="tokens@college.edu", password="Password123!")
        self.verify_url = "/api/v1/auth/verify-email/"
        self.forgot_url = "/api/v1/auth/password/forgot/"
        self.reset_url = "/api/v1/auth/password/reset/"

    def test_verify_email_happy_path(self):
        raw_token = create_email_verification_token(self.user)
        res = self.client.post(self.verify_url, {"token": raw_token}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["success"])

        self.user.refresh_from_db()
        self.assertTrue(self.user.is_email_verified)
        self.assertIsNotNone(self.user.email_verified_at)

    def test_reused_verification_token_is_rejected(self):
        raw_token = create_email_verification_token(self.user)
        # First use
        res1 = self.client.post(self.verify_url, {"token": raw_token}, format="json")
        self.assertEqual(res1.status_code, status.HTTP_200_OK)

        # Second use must be rejected
        res2 = self.client.post(self.verify_url, {"token": raw_token}, format="json")
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res2.data["error"]["code"], "VALIDATION_ERROR")

    def test_expired_verification_token_is_rejected(self):
        raw_token = create_email_verification_token(self.user)
        # Manually expire the token
        token_hash = hash_token(raw_token)
        EmailVerificationToken.objects.filter(token_hash=token_hash).update(
            expires_at=timezone.now() - timedelta(hours=1)
        )

        res = self.client.post(self.verify_url, {"token": raw_token}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("expired", str(res.data["error"]["details"]))

    def test_password_forgot_always_returns_202(self):
        # Existing user returns 202
        res1 = self.client.post(self.forgot_url, {"email": "tokens@college.edu"})
        self.assertEqual(res1.status_code, status.HTTP_202_ACCEPTED)

        # Non-existent user also returns 202 (prevents enumeration)
        res2 = self.client.post(self.forgot_url, {"email": "nonexistent@college.edu"})
        self.assertEqual(res2.status_code, status.HTTP_202_ACCEPTED)

    def test_password_reset_happy_path(self):
        raw_token = create_password_reset_token(self.user)
        payload = {
            "token": raw_token,
            "new_password": "BrandNewPassword123!",
            "new_password_confirm": "BrandNewPassword123!",
        }
        res = self.client.post(self.reset_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Verify login works with new password
        login_res = self.client.post(
            "/api/v1/auth/login/",
            {"email": "tokens@college.edu", "password": "BrandNewPassword123!"},
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)

    def test_reused_password_reset_token_rejected(self):
        raw_token = create_password_reset_token(self.user)
        payload = {
            "token": raw_token,
            "new_password": "NewPassword123!",
            "new_password_confirm": "NewPassword123!",
        }
        res1 = self.client.post(self.reset_url, payload, format="json")
        self.assertEqual(res1.status_code, status.HTTP_200_OK)

        res2 = self.client.post(self.reset_url, payload, format="json")
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)
