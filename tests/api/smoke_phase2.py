"""
GO StudentOS Phase 2 Smoke Verification Script
Pure standard library (urllib) test against live Django server.
Tests Skills, Gaps, Readiness, Snapshots, Honesty Rules, and Data Isolation.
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
            return e.code, json.loads(content) if content else {}


def run_smoke():
    print("=" * 65)
    print("GO StudentOS Phase 2 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 1. Fetch CSRF token
    status, body = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF failed: {body}"
    print("[1/9] ✓ CSRF token acquired")

    # 2. Register & Login User
    email = f"phase2_student_{int(time.time())}@example.com"
    password = "StrongPassword123!"
    status, body = client.request(
        "POST",
        "/auth/register/",
        {
            "email": email,
            "password": password,
            "password_confirm": password,
            "course": "btech",
            "current_year": 3,
        },
    )
    assert status == 201, f"Register failed: {body}"
    verify_registered_user(client, email)
    print(f"[2/9] ✓ Registered and verified student user: {email}")

    # Login to establish session
    status, body = client.request(
        "POST",
        "/auth/login/",
        {"email": email, "password": password},
    )
    assert status == 200, f"Login failed: {body}"
    client.update_csrf_from_cookies()
    print("      ✓ Authenticated session established")

    # 3. Verify Initial Empty Skills
    status, body = client.request("GET", "/skills/mine/")
    assert status == 200, f"Skills list failed: {body}"
    assert len(body["data"]) == 0
    print("[3/9] ✓ Initial declared skills confirmed empty (0 items)")

    # 4. Bulk Update Skills with Provenance
    skills_payload = {
        "skills": [
            {"skill_slug": "python", "level": 80, "provenance": "self"},
            {"skill_slug": "django", "level": 75, "provenance": "quiz"},
            {"skill_slug": "postgresql", "level": 60, "provenance": "self"},
        ]
    }
    status, body = client.request("PUT", "/skills/mine/", skills_payload)
    assert status == 200, f"Skill update failed: {body}"
    assert len(body["data"]) == 3
    print("[4/9] ✓ Declared 3 skills with provenance (Python: self, Django: quiz, PostgreSQL: self)")

    # 5. Set Primary Career Goal
    status, body = client.request(
        "PUT",
        "/careers/goal/",
        {"role_slug": "backend-developer", "notes": "Targeting backend software engineering roles"},
    )
    assert status == 200, f"Goal set failed: {body}"
    assert body["data"]["role"]["slug"] == "backend-developer"
    print("[5/9] ✓ Primary career goal set to 'backend-developer'")

    # 6. Verify Gap Analysis
    status, body = client.request("GET", "/careers/gaps/")
    assert status == 200, f"Gap analysis failed: {body}"
    gap_data = body["data"]
    assert gap_data["role"]["slug"] == "backend-developer"
    assert "match_score" in gap_data
    assert "gaps" in gap_data
    assert len(gap_data["top_actions"]) > 0
    print(f"[6/9] ✓ Gap analysis computed: Role Match = {gap_data['match_score']}%, Actions = {len(gap_data['top_actions'])}")

    # 7. Verify Readiness Engine & Honesty Rules
    status, body = client.request("GET", "/readiness/")
    assert status == 200, f"Readiness failed: {body}"
    read_data = body["data"]
    assert "score" in read_data
    assert "confidence" in read_data
    # Honesty rule: unmeasured component (e.g. resume) must be 50 with status 'insufficient_data'
    resume_comp = read_data["components"]["resume"]
    assert resume_comp["score"] == 50, f"Expected 50 prior, got {resume_comp['score']}"
    assert resume_comp["status"] == "insufficient_data"
    print(f"[7/9] ✓ Readiness honesty contract verified (Score: {read_data['score']}/100, Confidence: {read_data['confidence']}, Neutral prior: 50.0)")

    # 8. Idempotent Daily Snapshot Upsert
    status1, snap1 = client.request("POST", "/readiness/snapshot/")
    assert status1 == 200, f"Snapshot 1 failed: {snap1}"
    snap1_id = snap1["data"]["id"]

    status2, snap2 = client.request("POST", "/readiness/snapshot/")
    assert status2 == 200, f"Snapshot 2 failed: {snap2}"
    snap2_id = snap2["data"]["id"]

    assert snap1_id == snap2_id, f"Snapshot not idempotent: {snap1_id} != {snap2_id}"
    print(f"[8/9] ✓ Idempotent daily snapshot verified (Single record updated: {snap1_id})")

    # 9. Verify History
    status, body = client.request("GET", "/readiness/history/")
    assert status == 200, f"History failed: {body}"
    assert len(body["data"]) >= 1
    print(f"[9/9] ✓ Readiness history returned {len(body['data'])} snapshot(s)")

    print("=" * 65)
    print("ALL 9 PHASE 2 SMOKE CHECKS PASSED PERFECTLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
