"""Link GitHub (and future OAuth provider) accounts with DPDP consent records.

Flow:
  1. Frontend fetches the privacy notice from GET /api/connect/<provider>/start/
  2. Student ticks both consent & 18+ checkboxes; POST .../start/ records consent & returns URL
  3. Provider redirects to FRONTEND_URL/connect/<provider>?code=...&state=...
  4. Callback page calls POST /api/connect/<provider>/ with {code, state}
  Disconnect:        DELETE /api/connect/<provider>/
  Delete all linked: DELETE /api/connect/
"""

from collections import Counter
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.careers.models import Skill, StudentSkill
from apps.students.models import StudentProfile

from .social_models import ConsentRecord, LinkedProfile

NOTICE_VERSION = "3"  # Raise whenever any privacy notice text changes.

NOTICES = {
    "github": (
        "We collect your GitHub username, avatar link, public repository "
        "count and the languages of your repositories, to show your skills "
        "and career roadmap. We keep it until you disconnect or delete it."
    ),
    "linkedin": (
        "We collect your LinkedIn ID, full name, email address, and profile "
        "picture link using OpenID Connect to verify and link your account "
        "to your GO StudentOS profile. We keep it until you disconnect or delete it."
    ),
}

PROVIDERS = {
    "github": {
        "label": "GitHub",
        "authorize": "https://github.com/login/oauth/authorize",
        "token": "https://github.com/login/oauth/access_token",
        "scope": "",  # empty scope = read-only access to public data
    },
    "linkedin": {
        "label": "LinkedIn",
        "authorize": "https://www.linkedin.com/oauth/v2/authorization",
        "token": "https://www.linkedin.com/oauth/v2/accessToken",
        "scope": "openid profile email",
        "userinfo": "https://api.linkedin.com/v2/userinfo",
    },
}

# GitHub language name -> GO StudentOS career roadmap skill slug
LANGUAGE_SLUGS = {
    "Python": "python",
    "JavaScript": "javascript",
    "TypeScript": "typescript",
    "Java": "java",
    "C++": "cpp",
    "C": "c",
    "C#": "csharp",
    "Go": "go",
    "Rust": "rust",
    "Kotlin": "kotlin",
    "Swift": "swift",
    "PHP": "php",
    "Ruby": "ruby",
    "HTML": "html",
    "CSS": "css",
}


class OAuthUpstreamError(Exception):
    """Raised when an upstream OAuth provider request fails."""


def _contact_email() -> str:
    raw = str(getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@studentos.local") or "")
    match = re.search(r"<([^>]+)>", raw)
    if match:
        return match.group(1).strip()
    return raw.strip() or "no-reply@studentos.local"


def get_notice_details(provider: str) -> dict:
    contact = _contact_email()
    if provider == "linkedin":
        what = "LinkedIn: LinkedIn ID, name, email address, and profile picture link."
        sharing = (
            "Stored in the GO StudentOS application database. Requests go directly to LinkedIn "
            "(linkedin.com / api.linkedin.com) using a one-time OAuth token that is never saved."
        )
        revoke_place = "LinkedIn permitted services settings"
    else:
        what = (
            "GitHub: username, avatar link, public repository count, and repository languages "
            "(read-only public profile access)."
        )
        sharing = (
            "Stored in the GO StudentOS application database. API requests go directly to GitHub "
            "(github.com and api.github.com) using a one-time OAuth token that is never saved."
        )
        revoke_place = "GitHub settings"

    return {
        "who_we_are": f"GO StudentOS Career Platform (contact: {contact})",
        "what_we_collect": what,
        "why": "To show your skills and career roadmap, and to link your external account to your GO StudentOS profile.",
        "sharing": sharing,
        "how_long": (
            "Stored until you disconnect the account or delete your connected data. "
            "Database backups follow the deployment host's retention policy while live data is deleted immediately. "
            "We keep an audit record of when you consented and withdrew consent."
        ),
        "your_choices": (
            f"Disconnect or delete at any time in Settings. You can also revoke access in your {revoke_place}. "
            f"You can ask to see, export, or correct your data, or raise a complaint, at {contact}. "
            "You may also complain to the Data Protection Board of India."
        ),
        "age": "Connecting accounts is only for people aged 18 or over.",
    }


def _error_response(code: str, message: str, http_status: int, details: dict | None = None) -> Response:
    return Response(
        {
            "success": False,
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
            },
        },
        status=http_status,
    )


def client(provider: str) -> tuple[str, str]:
    prefix = provider.upper()
    return (
        str(getattr(settings, f"{prefix}_CLIENT_ID", "") or "").strip(),
        str(getattr(settings, f"{prefix}_CLIENT_SECRET", "") or "").strip(),
    )


def is_provider_configured(provider: str) -> bool:
    client_id, secret = client(provider)
    return bool(client_id and secret)


def redirect_uri(provider: str) -> str:
    base = str(getattr(settings, "FRONTEND_URL", "http://localhost:3000") or "").rstrip("/")
    return f"{base}/connect/{provider}"


def get_json(url: str, token: str):
    req = Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "GO-StudentOS-OAuth/1.0",
        },
        method="GET",
    )
    try:
        with urlopen(req, timeout=10) as resp:
            if resp.status >= 400:
                raise OAuthUpstreamError(f"GitHub returned HTTP {resp.status}")
            return json.loads(resp.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        raise OAuthUpstreamError(f"Upstream request failed: {exc}") from exc


def _post_form_json(url: str, data: dict) -> dict:
    encoded = urlencode(data).encode("utf-8")
    req = Request(
        url,
        data=encoded,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "GO-StudentOS-OAuth/1.0",
        },
        method="POST",
    )
    try:
        with urlopen(req, timeout=10) as resp:
            if resp.status >= 400:
                raise OAuthUpstreamError(f"Token endpoint returned HTTP {resp.status}")
            return json.loads(resp.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        raise OAuthUpstreamError(f"Token exchange failed: {exc}") from exc


def github_profile(token: str) -> dict:
    user = get_json("https://api.github.com/user", token)
    login = user.get("login")
    if not login:
        raise OAuthUpstreamError("GitHub user response missing login")
    repos = get_json(
        f"https://api.github.com/users/{login}/repos?per_page=100&sort=pushed",
        token,
    )
    if not isinstance(repos, list):
        repos = []
    own = [r for r in repos if isinstance(r, dict) and not r.get("fork")]
    counts = Counter(r["language"] for r in own if r.get("language"))
    language_counts = {
        LANGUAGE_SLUGS[name]: count
        for name, count in counts.most_common()
        if name in LANGUAGE_SLUGS
    }
    return {
        "username": login,
        "avatar": user.get("avatar_url") or "",
        "public_repos": int(user.get("public_repos") or 0),
        "skills": list(language_counts.keys()),
        "skill_repo_counts": language_counts,
    }


def linkedin_profile(token: str) -> dict:
    info = get_json(PROVIDERS["linkedin"]["userinfo"], token)
    sub = info.get("sub")
    if not sub:
        raise OAuthUpstreamError("LinkedIn userinfo response missing subject ID")
    return {
        "sub": str(sub),
        "name": info.get("name") or "",
        "email": info.get("email") or "",
        "avatar": info.get("picture") or "",
    }


def _sync_github_oauth_skills(user, profile_data: dict) -> None:
    """
    Sync detected GitHub languages into StudentSkill rows with provenance='github'
    when a StudentProfile exists, without overwriting higher-confidence evidence.
    """
    student_profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not student_profile:
        return

    counts = profile_data.get("skill_repo_counts") or {}
    slugs = list(profile_data.get("skills") or [])
    if not slugs:
        return

    skill_map = {s.slug: s for s in Skill.objects.filter(slug__in=slugs)}
    username = profile_data.get("username", "")
    today = timezone.now().date()

    with transaction.atomic():
        for slug in slugs:
            skill_obj = skill_map.get(slug)
            if not skill_obj:
                continue
            repo_count = int(counts.get(slug, 1) or 1)
            computed_level = min(85, 35 + repo_count * 10)
            existing = StudentSkill.objects.filter(
                profile=student_profile,
                skill=skill_obj,
                deleted_at__isnull=True,
            ).first()
            evidence = {
                "source": "github_oauth",
                "username": username,
                "repo_count": repo_count,
            }
            if existing is None:
                StudentSkill.objects.create(
                    profile=student_profile,
                    skill=skill_obj,
                    level=computed_level,
                    provenance="github",
                    evidence=evidence,
                    last_used_at=today,
                )
            elif existing.provenance == "github":
                existing.level = max(existing.level, computed_level)
                existing.evidence = evidence
                existing.last_used_at = today
                existing.save(update_fields=["level", "evidence", "last_used_at", "updated_at"])


def active_consent(user, provider: str):
    return ConsentRecord.objects.filter(
        user=user,
        provider=provider,
        notice_version=NOTICE_VERSION,
        withdrawn_at__isnull=True,
    )


def remove_link(user, **filters):
    provider_filter = filters.get("provider")
    with transaction.atomic():
        LinkedProfile.objects.filter(user=user, **filters).delete()
        now = timezone.now()
        ConsentRecord.objects.filter(
            user=user,
            withdrawn_at__isnull=True,
            **filters,
        ).update(withdrawn_at=now)

        # Clean up StudentSkill rows that came strictly from github_oauth when disconnecting
        if provider_filter is None or provider_filter == "github":
            student_profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
            if student_profile:
                for ss in StudentSkill.objects.filter(
                    profile=student_profile,
                    provenance="github",
                    deleted_at__isnull=True,
                ):
                    if isinstance(ss.evidence, dict) and ss.evidence.get("source") == "github_oauth":
                        ss.deleted_at = now
                        ss.save(update_fields=["deleted_at", "updated_at"])


def _serialize_link(link: LinkedProfile) -> dict:
    payload = dict(link.data or {})
    return {
        "provider": link.provider,
        "username": payload.get("username", ""),
        "name": payload.get("name", ""),
        "email": payload.get("email", ""),
        "sub": payload.get("sub", ""),
        "avatar": payload.get("avatar", ""),
        "public_repos": payload.get("public_repos", 0),
        "skills": payload.get("skills", []),
        "updated_at": link.updated_at.isoformat() if link.updated_at else None,
    }


class StartView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="social_connect_start_get",
        summary="Get privacy notice and configuration state for connecting an external provider",
    )
    def get(self, request, provider):
        if provider not in PROVIDERS:
            raise NotFound("Unknown provider")
        return Response(
            {
                "provider": provider,
                "label": PROVIDERS[provider]["label"],
                "notice": NOTICES[provider],
                "notice_details": get_notice_details(provider),
                "version": NOTICE_VERSION,
                "configured": is_provider_configured(provider),
                "callback_url": redirect_uri(provider),
            }
        )

    @extend_schema(
        operation_id="social_connect_start_post",
        summary="Record user DPDP consent and generate signed OAuth authorization URL",
    )
    def post(self, request, provider):
        if provider not in PROVIDERS:
            raise NotFound("Unknown provider")
        if (
            request.data.get("agreed") is not True
            or request.data.get("is_adult") is not True
            or request.data.get("version") != NOTICE_VERSION
        ):
            raise ValidationError("Agreement to the current notice and age 18+ are required")

        client_id, secret = client(provider)
        if not client_id or not secret:
            prefix = provider.upper()
            return _error_response(
                "OAUTH_NOT_CONFIGURED",
                f"{PROVIDERS[provider]['label']} OAuth is not configured on this server. "
                f"Set {prefix}_CLIENT_ID and {prefix}_CLIENT_SECRET environment variables.",
                status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if not active_consent(request.user, provider).exists():
            ConsentRecord.objects.create(
                user=request.user,
                provider=provider,
                notice_version=NOTICE_VERSION,
            )
        config = PROVIDERS[provider]
        state = signing.dumps({"user": str(request.user.pk)}, salt=f"oauth-{provider}")
        query = urlencode(
            {
                "response_type": "code",
                "client_id": client_id,
                "redirect_uri": redirect_uri(provider),
                "scope": config["scope"],
                "state": state,
            }
        )
        return Response({"url": f"{config['authorize']}?{query}"})


class DeleteAllView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="social_connect_list",
        summary="List user's linked external accounts and active consents",
    )
    def get(self, request):
        links = LinkedProfile.objects.filter(user=request.user).order_by("provider")
        consents = ConsentRecord.objects.filter(user=request.user).order_by("-given_at")[:10]
        return Response(
            {
                "links": [_serialize_link(link) for link in links],
                "providers": {
                    key: {
                        "label": cfg["label"],
                        "configured": is_provider_configured(key),
                        "callback_url": redirect_uri(key),
                        "notice_version": NOTICE_VERSION,
                    }
                    for key, cfg in PROVIDERS.items()
                },
                "consents": [
                    {
                        "provider": c.provider,
                        "notice_version": c.notice_version,
                        "given_at": c.given_at.isoformat() if c.given_at else None,
                        "withdrawn_at": c.withdrawn_at.isoformat() if c.withdrawn_at else None,
                    }
                    for c in consents
                ],
            }
        )

    @extend_schema(
        operation_id="social_connect_delete_all",
        summary="Delete all linked external profiles and withdraw active consent",
    )
    def delete(self, request):
        remove_link(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ConnectView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="social_connect_provider_get",
        summary="Get linked profile status for a specific provider",
    )
    def get(self, request, provider):
        if provider not in PROVIDERS:
            raise NotFound("Unknown provider")
        link = LinkedProfile.objects.filter(user=request.user, provider=provider).first()
        consent = active_consent(request.user, provider).first()
        return Response(
            {
                "provider": provider,
                "connected": link is not None,
                "configured": is_provider_configured(provider),
                "profile": _serialize_link(link) if link else None,
                "consent_given_at": consent.given_at.isoformat() if consent else None,
            }
        )

    @extend_schema(
        operation_id="social_connect_provider_delete",
        summary="Disconnect a specific external provider and withdraw active consent",
    )
    def delete(self, request, provider):
        if provider not in PROVIDERS:
            raise NotFound("Unknown provider")
        remove_link(request.user, provider=provider)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        operation_id="social_connect_provider_post",
        summary="Complete OAuth code exchange and link verified provider profile",
    )
    def post(self, request, provider):
        if provider not in PROVIDERS:
            raise NotFound("Unknown provider")
        try:
            data = signing.loads(
                request.data.get("state", ""),
                salt=f"oauth-{provider}",
                max_age=600,
            )
        except signing.BadSignature:
            raise ValidationError("Invalid or expired state")

        if str(data.get("user")) != str(request.user.pk):
            raise ValidationError("State belongs to another user")

        if not active_consent(request.user, provider).exists():
            raise PermissionDenied("Consent is missing")

        client_id, secret = client(provider)
        if not client_id or not secret:
            return _error_response(
                "OAUTH_NOT_CONFIGURED",
                f"{PROVIDERS[provider]['label']} OAuth is not configured on this server.",
                status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        code = str(request.data.get("code") or "").strip()
        if not code:
            raise ValidationError("Authorization code is required")

        try:
            token_payload = _post_form_json(
                PROVIDERS[provider]["token"],
                {
                    "grant_type": "authorization_code",
                    "code": code,
                    "client_id": client_id,
                    "client_secret": secret,
                    "redirect_uri": redirect_uri(provider),
                },
            )
            token = token_payload.get("access_token")
            if not token:
                raise ValidationError(token_payload.get("error_description") or "Authorization failed")
            if provider == "linkedin":
                profile = linkedin_profile(token)
                stored_data = {
                    "sub": profile["sub"],
                    "name": profile["name"],
                    "email": profile["email"],
                    "avatar": profile["avatar"],
                }
            else:
                profile = github_profile(token)
                stored_data = {
                    "username": profile["username"],
                    "avatar": profile["avatar"],
                    "public_repos": profile["public_repos"],
                    "skills": profile["skills"],
                }
        except OAuthUpstreamError:
            return _error_response(
                "UPSTREAM_ERROR",
                f"Could not reach {provider}",
                status.HTTP_502_BAD_GATEWAY,
            )

        # Store a clean public summary (without persisting the OAuth access token).
        LinkedProfile.objects.update_or_create(
            user=request.user,
            provider=provider,
            defaults={"data": stored_data},
        )
        if provider == "github":
            _sync_github_oauth_skills(request.user, profile)

        return Response(stored_data, status=status.HTTP_200_OK)
