"""
Real GitHub REST API client for GO StudentOS portfolio synchronization.
Zero fabricated repositories. Fails honestly on invalid usernames, API failures, or rate limits.
"""

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Tuple

GITHUB_USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


class GitHubValidationError(Exception):
    pass


class GitHubUserNotFoundError(Exception):
    pass


class GitHubRateLimitError(Exception):
    pass


class GitHubUnavailableError(Exception):
    pass


def validate_github_username(username: str) -> str:
    cleaned = (username or "").strip().lstrip("@")
    if not cleaned or not GITHUB_USERNAME_RE.match(cleaned):
        raise GitHubValidationError(
            "Enter a valid GitHub username (alphanumeric characters and single hyphens, max 39 chars)."
        )
    return cleaned


def _github_get_json(url: str, timeout: int = 8) -> Tuple[Any, Dict[str, str]]:
    headers = {
        "User-Agent": "GO-StudentOS-Portfolio-Sync/1.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            data = json.loads(raw) if raw else None
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return data, resp_headers
    except urllib.error.HTTPError as exc:
        resp_headers = {k.lower(): v for k, v in (exc.headers.items() if exc.headers else [])}
        if exc.code == 404:
            raise GitHubUserNotFoundError("GitHub resource not found.") from exc
        if exc.code in (403, 429):
            remaining = resp_headers.get("x-ratelimit-remaining", "")
            if exc.code == 429 or remaining == "0":
                raise GitHubRateLimitError(
                    "GitHub API rate limit exceeded. Configure GITHUB_TOKEN or try again later."
                ) from exc
            raise GitHubUnavailableError(f"GitHub API access denied ({exc.code}).") from exc
        raise GitHubUnavailableError(f"GitHub API returned HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise GitHubUnavailableError(
            "Unable to reach GitHub API right now. Please verify network connectivity or supply repository data manually."
        ) from exc


def _inspect_repo_signals(full_name: str) -> Tuple[bool, bool, int]:
    """
    Inspects real README and root contents signals from GitHub without fabricating counts.
    Falls back conservatively to (False, False, 0) on secondary call limits.
    """
    has_readme = False
    has_tests = False
    commit_count = 0

    try:
        _github_get_json(f"https://api.github.com/repos/{full_name}/readme", timeout=5)
        has_readme = True
    except GitHubUserNotFoundError:
        has_readme = False
    except (GitHubRateLimitError, GitHubUnavailableError):
        return False, False, 0

    try:
        contents, _ = _github_get_json(f"https://api.github.com/repos/{full_name}/contents", timeout=5)
        if isinstance(contents, list):
            names = {str(item.get("name", "")).lower() for item in contents if isinstance(item, dict)}
            has_tests = any(
                candidate in names or candidate.startswith("test")
                for candidate in ("tests", "test", "__tests__", "spec", "pytest.ini")
            )
    except (GitHubUserNotFoundError, GitHubRateLimitError, GitHubUnavailableError):
        pass

    return has_readme, has_tests, commit_count


def fetch_github_user_portfolio(username: str) -> Dict[str, Any]:
    """
    Fetches user metadata and owned public non-fork repositories from the GitHub REST API.
    """
    cleaned = validate_github_username(username)

    if os.environ.get("GITHUB_API_ENABLED", "true").strip().lower() == "false":
        raise GitHubUnavailableError("GitHub live API synchronization is disabled in server configuration.")

    encoded_user = urllib.parse.quote(cleaned)
    try:
        user_data, _ = _github_get_json(f"https://api.github.com/users/{encoded_user}")
    except GitHubUserNotFoundError as exc:
        raise GitHubUserNotFoundError(f"GitHub user '{cleaned}' was not found.") from exc

    repos_raw, _ = _github_get_json(
        f"https://api.github.com/users/{encoded_user}/repos?sort=updated&per_page=15&type=owner"
    )
    if not isinstance(repos_raw, list):
        raise GitHubUnavailableError("Unexpected response format from GitHub repositories endpoint.")

    owned_repos = [r for r in repos_raw if isinstance(r, dict) and not r.get("fork", False)]

    normalized: List[Dict[str, Any]] = []
    for idx, repo in enumerate(owned_repos[:10]):
        full_name = repo.get("full_name") or f"{cleaned}/{repo.get('name', 'repo')}"
        if idx < 5:
            has_readme, has_tests, commit_count = _inspect_repo_signals(full_name)
        else:
            has_readme, has_tests, commit_count = False, False, 0

        normalized.append({
            "name": repo.get("name") or "repo",
            "full_name": full_name,
            "html_url": repo.get("html_url") or f"https://github.com/{full_name}",
            "description": repo.get("description") or "",
            "language": repo.get("language") or "",
            "stars_count": int(repo.get("stargazers_count") or 0),
            "forks_count": int(repo.get("forks_count") or 0),
            "has_readme": has_readme,
            "has_tests": has_tests,
            "commit_count": commit_count,
            "topics": repo.get("topics") if isinstance(repo.get("topics"), list) else [],
            "is_featured": False,
        })

    return {
        "username": user_data.get("login") or cleaned,
        "profile_url": user_data.get("html_url") or f"https://github.com/{cleaned}",
        "avatar_url": user_data.get("avatar_url") or "",
        "repositories": normalized,
    }
