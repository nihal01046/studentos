from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerificationToken
from apps.accounts.services import create_email_verification_token

User = get_user_model()


class AuthTests(TestCase):
    def setUp(self):
        cache.clear()  # Section E Bug 10: clear cache so throttles don't leak
        self.client = APIClient()
        self.register_url = "/api/v1/auth/register/"
        self.verify_url = "/api/v1/auth/verify-email/"
        self.resend_url = "/api/v1/auth/resend-verification/"
        self.login_url = "/api/v1/auth/login/"
        self.token_url = "/api/v1/auth/token/"
        self.token_refresh_url = "/api/v1/auth/token/refresh/"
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

    def test_weak_password_returns_password_field_error(self):
        payload = {
            "email": "weakpw@college.edu",
            "password": "12345678",
            "password_confirm": "12345678",
            "first_name": "Test",
            "last_name": "Student",
        }
        res = self.client.post(self.register_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("password", res.data["error"]["details"])
        self.assertNotIn("non_field_errors", res.data["error"]["details"])

    def test_login_happy_path(self):
        user = User.objects.create_user(
            email="login@college.edu",
            password="Password123!",
            is_email_verified=True,
        )
        payload = {"email": "login@college.edu", "password": "Password123!"}
        res = self.client.post(self.login_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["user"]["email"], "login@college.edu")

    def test_unverified_login_rejected(self):
        User.objects.create_user(email="unverified@college.edu", password="Password123!")
        res = self.client.post(
            self.login_url,
            {"email": "unverified@college.edu", "password": "Password123!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            res.json()["error"]["message"],
            "Please verify your email before signing in.",
        )
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_verified_login_works(self):
        user = User.objects.create_user(email="verify_then_login@college.edu", password="Password123!")
        raw_token = create_email_verification_token(user)
        verify_res = self.client.post(self.verify_url, {"token": raw_token}, format="json")
        self.assertEqual(verify_res.status_code, status.HTTP_200_OK)

        login_res = self.client.post(
            self.login_url,
            {"email": "verify_then_login@college.edu", "password": "Password123!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_200_OK)

    def test_wrong_password_on_unverified_account_gives_generic_error(self):
        User.objects.create_user(email="unverified_wrong@college.edu", password="Password123!")
        res_unknown = self.client.post(
            self.login_url,
            {"email": "nobody@college.edu", "password": "WrongPassword!"},
            format="json",
        )
        res_wrong_pw = self.client.post(
            self.login_url,
            {"email": "unverified_wrong@college.edu", "password": "WrongPassword!"},
            format="json",
        )
        self.assertEqual(res_unknown.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res_wrong_pw.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res_wrong_pw.json()["error"]["message"], "Invalid email or password.")
        self.assertEqual(res_unknown.json()["error"]["message"], res_wrong_pw.json()["error"]["message"])

    def test_jwt_token_endpoints_require_verified_email(self):
        user = User.objects.create_user(email="jwt_user@college.edu", password="Password123!")

        # Wrong password on unverified account returns generic auth failure, not unverified message
        bad_pw_res = self.client.post(
            self.token_url,
            {"email": "jwt_user@college.edu", "password": "WrongPassword!"},
            format="json",
        )
        self.assertEqual(bad_pw_res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("verify your email", bad_pw_res.json()["error"]["message"].lower())

        # Valid password on unverified account is rejected without issuing tokens
        unverified_res = self.client.post(
            self.token_url,
            {"email": "jwt_user@college.edu", "password": "Password123!"},
            format="json",
        )
        self.assertEqual(unverified_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            unverified_res.json()["error"]["message"],
            "Please verify your email before signing in.",
        )
        self.assertNotIn("access", unverified_res.json().get("data", {}))

        # Verify user and verify JWT obtain + refresh succeed
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])
        ok_res = self.client.post(
            self.token_url,
            {"email": "jwt_user@college.edu", "password": "Password123!"},
            format="json",
        )
        self.assertEqual(ok_res.status_code, status.HTTP_200_OK)
        tokens = ok_res.json()["data"]
        self.assertIn("access", tokens)
        self.assertIn("refresh", tokens)

        refresh_ok = self.client.post(
            self.token_refresh_url,
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_ok.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_ok.json()["data"])

        # Revoke email verification and ensure token refresh also rejects unverified account
        user.is_email_verified = False
        user.save(update_fields=["is_email_verified"])
        refresh_blocked = self.client.post(
            self.token_refresh_url,
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            refresh_blocked.json()["error"]["message"],
            "Please verify your email before signing in.",
        )

    def test_register_email_delivery_failure_logs_without_500_and_allows_resend(self):
        mail.outbox.clear()
        payload = {
            "email": "smtpfail@college.edu",
            "password": "SecurePassword123!",
            "password_confirm": "SecurePassword123!",
            "first_name": "Meera",
            "last_name": "Nair",
        }
        with patch("apps.accounts.views.send_verification_email", side_effect=RuntimeError("SMTP unreachable")):
            with self.assertLogs("apps.accounts.views", level="ERROR") as captured_logs:
                reg_res = self.client.post(self.register_url, payload, format="json")

        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)
        reg_json = reg_res.json()
        self.assertTrue(reg_json["success"])
        self.assertFalse(reg_json["data"]["email_sent"])
        self.assertIn("smtpfail@college.edu", reg_json["message"])
        self.assertTrue(any("Failed to send verification email during registration" in msg for msg in captured_logs.output))

        user = User.objects.get(email="smtpfail@college.edu")
        self.assertFalse(user.is_email_verified)
        self.assertEqual(EmailVerificationToken.objects.filter(user=user).count(), 1)

        # User can request verification email again cleanly
        resend_res = self.client.post(self.resend_url, {"email": "smtpfail@college.edu"}, format="json")
        self.assertEqual(resend_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["smtpfail@college.edu"])

    def test_resend_verification_returns_503_on_email_failure(self):
        User.objects.create_user(email="resendfail@college.edu", password="Password123!")
        with patch("apps.accounts.views.send_verification_email", side_effect=RuntimeError("SMTP unreachable")):
            with self.assertLogs("apps.accounts.views", level="ERROR"):
                res = self.client.post(self.resend_url, {"email": "resendfail@college.edu"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(res.json()["error"]["code"], "SERVICE_UNAVAILABLE")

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
