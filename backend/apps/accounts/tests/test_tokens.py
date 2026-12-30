from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.cache import cache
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
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(email="tokens@college.edu", password="Password123!")
        self.verify_url = "/api/v1/auth/verify-email/"
        self.forgot_url = "/api/v1/auth/password/forgot/"
        self.reset_url = "/api/v1/auth/password/reset/"

    def test_verify_email_happy_path(self):
        raw_token = create_email_verification_token(self.user)
        res = self.client.post(self.verify_url, {"token": raw_token}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.json()["success"])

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
        self.assertFalse(self.user.is_email_verified)
        self.assertIsNone(self.user.email_verified_at)

        raw_token = create_password_reset_token(self.user)
        payload = {
            "token": raw_token,
            "new_password": "BrandNewPassword123!",
            "new_password_confirm": "BrandNewPassword123!",
        }
        res = self.client.post(self.reset_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertTrue(self.user.is_email_verified)
        self.assertIsNotNone(self.user.email_verified_at)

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

    def test_registration_resend_and_forgot_password_email_delivery(self):
        """Emails are sent via Django's email backend with single-use URLs and never expose raw tokens via JSON."""
        import re
        from django.core import mail

        mail.outbox.clear()

        # 1. Register sends verification email
        reg_res = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "deliver@college.edu",
                "password": "StrongPassword123!",
                "password_confirm": "StrongPassword123!",
                "first_name": "Meera",
                "last_name": "Nair",
            },
            format="json",
        )
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("token", str(reg_res.json()["data"]).lower())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["deliver@college.edu"])
        self.assertIn("/verify-email?token=", mail.outbox[0].body)

        # 2. Resend verification sends a fresh link
        mail.outbox.clear()
        resend_res = self.client.post("/api/v1/auth/resend-verification/", {"email": "deliver@college.edu"}, format="json")
        self.assertEqual(resend_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        match_verify = re.search(r"verify-email\?token=([^\s]+)", mail.outbox[0].body)
        self.assertIsNotNone(match_verify)
        verify_token = match_verify.group(1)

        # Verify via extracted email link token, then confirm replay fails
        v_ok = self.client.post(self.verify_url, {"token": verify_token}, format="json")
        self.assertEqual(v_ok.status_code, status.HTTP_200_OK)
        v_replay = self.client.post(self.verify_url, {"token": verify_token}, format="json")
        self.assertEqual(v_replay.status_code, status.HTTP_400_BAD_REQUEST)

        # Invalid token fails cleanly
        v_bad = self.client.post(self.verify_url, {"token": "completely-invalid-token"}, format="json")
        self.assertEqual(v_bad.status_code, status.HTTP_400_BAD_REQUEST)

        # 3. Non-existent forgot password does not send an email
        mail.outbox.clear()
        fg_none = self.client.post(self.forgot_url, {"email": "nobody@college.edu"}, format="json")
        self.assertEqual(fg_none.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(len(mail.outbox), 0)

        # 4. Existing user forgot password sends reset URL with 1h expiry token
        fg_ok = self.client.post(self.forgot_url, {"email": "deliver@college.edu"}, format="json")
        self.assertEqual(fg_ok.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["deliver@college.edu"])
        match_reset = re.search(r"reset-password\?token=([^\s]+)", mail.outbox[0].body)
        self.assertIsNotNone(match_reset)
        reset_token = match_reset.group(1)

        # Reset password using token extracted from email
        r_ok = self.client.post(
            self.reset_url,
            {
                "token": reset_token,
                "new_password": "UpdatedPassword123!",
                "new_password_confirm": "UpdatedPassword123!",
            },
            format="json",
        )
        self.assertEqual(r_ok.status_code, status.HTTP_200_OK)

        # Replay of reset token rejected
        r_replay = self.client.post(
            self.reset_url,
            {
                "token": reset_token,
                "new_password": "UpdatedPassword456!",
                "new_password_confirm": "UpdatedPassword456!",
            },
            format="json",
        )
        self.assertEqual(r_replay.status_code, status.HTTP_400_BAD_REQUEST)
