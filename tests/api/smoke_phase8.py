"""
GO StudentOS Phase 8 Smoke Verification Script
Tests GitHub Portfolio synchronization, deterministic repository relevance scoring,
featured repository toggling, project recommendations, and readiness loop closure.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error
from http.cookiejar import CookieJar

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_verify import verify_registered_user

BASE_URL = "http://127.0.0.1:8000/api/v1"


class HttpClient:
    def __init__(self):
        self.cookie_jar = CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookie_jar)
        )
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def update_csrf_from_cookies(self):
        for cookie in self.cookie_jar:
            if cookie.name == "csrftoken":
                self.headers["X-CSRFToken"] = cookie.value

    def request(self, method, path, data=None):
        url = f"{BASE_URL}{path}"
        body = json.dumps(data).encode("utf-8") if data is not None else None
        self.update_csrf_from_cookies()
        req = urllib.request.Request(url, data=body, headers=self.headers, method=method)
        try:
            with self.opener.open(req) as res:
                self.update_csrf_from_cookies()
                content = res.read().decode("utf-8")
                return res.status, json.loads(content) if content else {}
        except urllib.error.HTTPError as e:
            self.update_csrf_from_cookies()
            content = e.read().decode("utf-8")
            try:
                data = json.loads(content) if content else {}
            except Exception:
                data = {"raw": content}
            return e.code, data


def run_smoke():
    print("=" * 65)
    print("GO StudentOS Phase 8 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 1. Acquire CSRF
    status, csrf_data = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF fetch failed: {csrf_data}"

    email = f"phase8_tester_{int(time.time())}@example.com"
    password = "SecurePassword123!"

    print(f"\n[1/7] Registering & logging in tester {email}...")
    status, reg_data = client.request("POST", "/auth/register/", {
        "email": email,
        "password": password,
        "password_confirm": password,
        "first_name": "Portfolio",
        "last_name": "Engineer",
        "course": "btech",
        "current_year": 3,
    })
    assert status == 201, f"Registration failed: {reg_data}"
    verify_registered_user(client, email)

    status, login_data = client.request("POST", "/auth/login/", {
        "email": email,
        "password": password,
    })
    assert status == 200, f"Login failed: {login_data}"
    client.update_csrf_from_cookies()
    print("  -> Authenticated session established.")

    # Set primary career goal to Backend Developer
    status, goal_data = client.request("PUT", "/careers/goal/", {
        "role_slug": "backend-developer",
        "notes": "Targeting high-scale backend roles",
    })
    assert status == 200, f"Set goal failed: {goal_data}"

    print("\n[2/7] Checking initial unconnected GitHub profile state...")
    status, prof_data = client.request("GET", "/github/profile/")
    assert status == 200, f"Profile fetch failed: {prof_data}"
    assert prof_data["data"]["connected"] is False, "Expected connected=False"
    print("  -> Confirmed clean empty state: No GitHub profile connected.")

    print("\n[3/7] Syncing GitHub repositories with explicit repository payload (no fake fallback)...")
    status, sync_data = client.request("POST", "/github/sync/", {
        "username": "octocat-tester",
        "repositories": [
            {
                "name": "backend-api-service",
                "full_name": "octocat-tester/backend-api-service",
                "html_url": "https://github.com/octocat-tester/backend-api-service",
                "description": "REST API with Django and PostgreSQL",
                "language": "Python",
                "stars_count": 3,
                "forks_count": 1,
                "has_readme": True,
                "has_tests": True,
                "commit_count": 15,
                "topics": ["python", "django", "postgresql", "rest-api"],
                "is_featured": True,
            },
            {
                "name": "sql-query-bench",
                "full_name": "octocat-tester/sql-query-bench",
                "html_url": "https://github.com/octocat-tester/sql-query-bench",
                "description": "Database indexing benchmarks",
                "language": "SQL",
                "stars_count": 1,
                "forks_count": 0,
                "has_readme": True,
                "has_tests": False,
                "commit_count": 6,
                "topics": ["postgresql", "sql"],
                "is_featured": False,
            },
        ],
    })
    assert status == 200, f"GitHub sync failed: {sync_data}"
    gh_profile = sync_data["data"]
    repos = gh_profile["repositories"]
    assert len(repos) == 2, f"Expected 2 synced repositories, got {len(repos)}"
    overall_score = float(gh_profile["overall_relevance_score"])
    assert overall_score > 0, "Overall relevance score must be computed"
    print(f"  -> Synced {len(repos)} repositories.")
    print(f"  -> Overall Role Relevance: {overall_score}%")

    print("\n[4/7] Verifying repository score rubric breakdowns...")
    top_repo = repos[0]
    breakdown = top_repo["score_breakdown"]
    assert "readme_score" in breakdown
    assert "skill_alignment_score" in breakdown
    assert "engineering_rigour_score" in breakdown
    print(f"  -> Top Repo '{top_repo['name']}': {top_repo['role_relevance_score']}% match")
    print(f"     README: {breakdown['readme_score']}/25, Skills: {breakdown['skill_alignment_score']}/40, Rigour: {breakdown['engineering_rigour_score']}/35")

    print("\n[5/7] Toggling featured repository status...")
    target_repo = repos[1]
    new_featured_status = not target_repo["is_featured"]
    status, toggle_data = client.request("PATCH", f"/github/repositories/{target_repo['id']}/", {
        "is_featured": new_featured_status,
    })
    assert status == 200, f"Toggle featured failed: {toggle_data}"
    assert toggle_data["data"]["is_featured"] == new_featured_status
    print(f"  -> Repository '{target_repo['name']}' featured status toggled to {new_featured_status}.")

    print("\n[6/7] Fetching deterministic project build recommendations...")
    status, rec_data = client.request("GET", "/github/recommendations/")
    assert status == 200, f"Recommendations fetch failed: {rec_data}"
    recs = rec_data["data"]["recommendations"]
    assert len(recs) >= 1, "Expected at least 1 project recommendation"
    print(f"  -> Received {len(recs)} grounded project recommendation(s):")
    for r in recs[:2]:
        print(f"     * [{r['target_gap']}] {r['title']}")

    print("\n[7/7] Verifying Readiness engine incorporates GitHub score...")
    status, readiness_data = client.request("GET", "/readiness/")
    assert status == 200, f"Readiness fetch failed: {readiness_data}"
    read_data = readiness_data["data"]
    github_comp = read_data["components"]["github"]
    assert github_comp["status"] == "measured", f"GitHub component should be measured, got {github_comp}"
    assert float(github_comp["score"]) > 0
    print(f"  -> Readiness overall score: {read_data['score']}/100")
    print(f"  -> GitHub component score: {github_comp['score']}/100 (status: {github_comp['status']})")

    print("\n" + "=" * 65)
    print("ALL 7 PHASE 8 SMOKE CHECKS PASSED PERFECTLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
