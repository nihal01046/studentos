import hashlib
import secrets
from datetime import timedelta
from django.contrib.sessions.models import Session
from django.utils import timezone
from apps.accounts.models import EmailVerificationToken, PasswordResetToken, User


def hash_token(raw_token: str) -> str:
    """Computes SHA-256 hash of a raw token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_token_pair() -> tuple[str, str]:
    """Generates a raw random token and its SHA-256 hash."""
    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_token(raw_token)
    return raw_token, token_hash


def create_email_verification_token(user: User) -> str:
    """
    Creates a single-use verification token with 24-hour expiration.
    Stores only the SHA-256 hash in the database.
    Returns the raw secret token to be sent to the user.
    """
    raw_token, token_hash = generate_token_pair()
    expires_at = timezone.now() + timedelta(hours=24)

    EmailVerificationToken.objects.create(
        user=user,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    return raw_token


def verify_email_with_token(raw_token: str) -> tuple[bool, str, User | None]:
    """
    Validates a raw token against stored SHA-256 hashes.
    Rejects expired or already-used tokens.
    """
    token_hash = hash_token(raw_token.strip())
    try:
        token_obj = EmailVerificationToken.objects.select_related("user").get(token_hash=token_hash)
    except EmailVerificationToken.DoesNotExist:
        return False, "Invalid or unrecognized verification token.", None

    if token_obj.used_at is not None:
        return False, "This verification token has already been used.", None

    if token_obj.expires_at <= timezone.now():
        return False, "This verification token has expired.", None

    # Mark as used and update user
    token_obj.used_at = timezone.now()
    token_obj.save(update_fields=["used_at"])

    user = token_obj.user
    user.is_email_verified = True
    user.email_verified_at = timezone.now()
    user.save(update_fields=["is_email_verified", "email_verified_at"])

    return True, "Email verified successfully.", user


def create_password_reset_token(user: User) -> str:
    """
    Creates a single-use password reset token with 1-hour expiration.
    Stores only the SHA-256 hash in the database.
    """
    raw_token, token_hash = generate_token_pair()
    expires_at = timezone.now() + timedelta(hours=1)

    PasswordResetToken.objects.create(
        user=user,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    return raw_token


def reset_password_with_token(raw_token: str, new_password: str) -> tuple[bool, str, User | None]:
    """
    Resets a user's password using a valid single-use token.
    Rejects expired or already-used tokens.
    Revokes all active sessions for the user.
    """
    token_hash = hash_token(raw_token.strip())
    try:
        token_obj = PasswordResetToken.objects.select_related("user").get(token_hash=token_hash)
    except PasswordResetToken.DoesNotExist:
        return False, "Invalid or unrecognized password reset token.", None

    if token_obj.used_at is not None:
        return False, "This password reset token has already been used.", None

    if token_obj.expires_at <= timezone.now():
        return False, "This password reset token has expired.", None

    now = timezone.now()
    token_obj.used_at = now
    token_obj.save(update_fields=["used_at"])

    user = token_obj.user
    user.set_password(new_password)
    user.is_email_verified = True
    if user.email_verified_at is None:
        user.email_verified_at = now
    user.save(update_fields=["password", "is_email_verified", "email_verified_at"])

    # Revoke all sessions
    revoke_user_sessions(user)

    return True, "Password has been successfully reset.", user


def revoke_user_sessions(user: User, keep_session_key: str | None = None):
    """
    Terminates active sessions for a user, optionally preserving the current one.
    """
    user_id_str = str(user.id)
    active_sessions = Session.objects.filter(expire_date__gte=timezone.now())

    for session in active_sessions:
        if keep_session_key and session.session_key == keep_session_key:
            continue
        try:
            data = session.get_decoded()
            if data.get("_auth_user_id") == user_id_str:
                session.delete()
        except Exception:
            pass
