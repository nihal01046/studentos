"""
Shared email-verification helper for API smoke scripts.
Reads the real verification link emitted by Django's console email backend when
running via run_live_smoke.py, with a standalone Django-ORM token fallback if a
smoke script is invoked individually, and always verifies via POST /auth/verify-email/.
"""

import email as email_stdlib
import os
import re
import sys
import time
import urllib.parse

EMAIL_DIVIDER = "-" * 79


def _extract_token_from_mail_log(target_email: str, log_path: str, timeout_s: float = 4.0) -> str | None:
    if not log_path:
        return None
    deadline = time.time() + timeout_s
    normalized_target = target_email.strip().lower()

    while time.time() < deadline:
        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
            blocks = raw.split(EMAIL_DIVIDER)
            for block in reversed(blocks):
                block_text = block.strip()
                if "To:" not in block_text or normalized_target not in block_text.lower():
                    continue
                mime_start = block_text.find("Content-Type:")
                if mime_start == -1:
                    continue
                msg = email_stdlib.message_from_string(block_text[mime_start:])
                to_header = str(msg.get("To", "")).lower()
                if normalized_target not in to_header:
                    continue
                payload = msg.get_payload(decode=True)
                body = payload.decode("utf-8", errors="replace") if isinstance(payload, bytes) else str(msg.get_payload())
                match = re.search(r"verify-email\?token=([^\s]+)", body)
                if match:
                    return urllib.parse.unquote(match.group(1))
        time.sleep(0.05)
    return None


def _mint_token_standalone(target_email: str) -> str:
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    backend_dir = os.path.join(project_root, "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

    import django
    django.setup()
    from apps.accounts.models import User
    from apps.accounts.services import create_email_verification_token

    user = User.objects.get(email=target_email.strip().lower())
    return create_email_verification_token(user)


def verify_registered_user(client, target_email: str) -> None:
    log_path = os.environ.get("STUDENTOS_SMOKE_MAIL_LOG", "").strip()
    raw_token = _extract_token_from_mail_log(target_email, log_path)
    if not raw_token:
        raw_token = _mint_token_standalone(target_email)

    status, body = client.request("POST", "/auth/verify-email/", {"token": raw_token})
    assert status == 200, f"Email verification failed for {target_email}: {status} {body}"
