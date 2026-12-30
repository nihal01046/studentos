"""
Transactional email delivery helpers for GO StudentOS accounts.
Uses Django's configured EMAIL_BACKEND (console in dev, locmem in test, SMTP in prod).
Never exposes secret tokens in API responses.
"""

import urllib.parse
from django.conf import settings
from django.core.mail import send_mail


def _frontend_base_url() -> str:
    return getattr(settings, "FRONTEND_URL", "http://localhost:3000").rstrip("/")


def send_verification_email(user, raw_token: str) -> int:
    verify_url = f"{_frontend_base_url()}/verify-email?token={urllib.parse.quote(raw_token)}"
    subject = "Verify your GO StudentOS email address"
    body = (
        f"Hello {user.first_name or 'there'},\n\n"
        "Please verify your GO StudentOS account email address by opening the link below:\n\n"
        f"{verify_url}\n\n"
        "This link expires in 24 hours and can only be used once.\n\n"
        "If you did not create a GO StudentOS account, you can ignore this email.\n"
    )
    return send_mail(
        subject=subject,
        message=body,
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@studentos.local"),
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_password_reset_email(user, raw_token: str) -> int:
    reset_url = f"{_frontend_base_url()}/reset-password?token={urllib.parse.quote(raw_token)}"
    subject = "Reset your GO StudentOS password"
    body = (
        f"Hello {user.first_name or 'there'},\n\n"
        "We received a request to reset the password for your GO StudentOS account.\n"
        "Use the link below within 1 hour to set a new password:\n\n"
        f"{reset_url}\n\n"
        "This link can only be used once. If you did not request a password reset, ignore this email.\n"
    )
    return send_mail(
        subject=subject,
        message=body,
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@studentos.local"),
        recipient_list=[user.email],
        fail_silently=False,
    )
