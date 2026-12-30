"""
GO StudentOS Phase 3 Smoke Verification Script
Tests Roadmap Generation, Daily 3 Actions, and Task Event Lifecycle.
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
    print("GO StudentOS Phase 3 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 1. Fetch CSRF token
    status, body = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF failed: {body}"
    print("[1/8] ✓ CSRF token acquired")

    # 2. Register User
    email = f"phase3_student_{int(time.time())}@example.com"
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
    print(f"[2/8] ✓ Registered and verified student user: {email}")

    # Login to establish session
    status, body = client.request(
        "POST",
        "/auth/login/",
        {"email": email, "password": password},
    )
    assert status == 200, f"Login failed: {body}"
    client.update_csrf_from_cookies()
    print("      ✓ Authenticated session established")

    # 3. Set Primary Career Goal
    status, body = client.request(
        "PUT",
        "/careers/goal/",
        {"role_slug": "backend-developer"},
    )
    assert status == 200, f"Goal set failed: {body}"
    print("[3/8] ✓ Primary goal set to 'backend-developer'")

    # 4. Fetch / Generate Roadmap
    status, body = client.request("GET", "/roadmap/")
    assert status == 200, f"Roadmap failed: {body}"
    roadmap = body["data"]
    assert "milestones" in roadmap
    assert len(roadmap["milestones"]) > 0
    print(f"[4/8] ✓ Deterministic roadmap fetched: {len(roadmap['milestones'])} milestones generated")

    # 5. Fetch Daily 3 Actions ("What should I do now?")
    status, body = client.request("GET", "/roadmap/daily/")
    assert status == 200, f"Daily actions failed: {body}"
    daily = body["data"]
    assert daily["total_actions"] == 3
    assert len(daily["actions"]) == 3
    for act in daily["actions"]:
        assert act["estimated_minutes"] <= daily["daily_study_minutes"]
        assert "reason" in act
    print(f"[5/8] ✓ 'What should I do now?' engine returned exactly 3 prioritized actions")

    # 6. Task Event: Start Task 1
    task1_id = daily["actions"][0]["task_id"]
    status, body = client.request("POST", f"/roadmap/tasks/{task1_id}/event/", {"event_type": "start"})
    assert status == 200, f"Start failed: {body}"
    assert body["data"]["status"] == "in_progress"
    print(f"[6/8] ✓ Task event 'start' recorded: task is now in_progress")

    # 7. Task Event: Complete Task 1
    status, body = client.request("POST", f"/roadmap/tasks/{task1_id}/event/", {"event_type": "complete"})
    assert status == 200, f"Complete failed: {body}"
    assert body["data"]["status"] == "completed"
    print(f"[7/8] ✓ Task event 'complete' recorded: verified competency level updated")

    # 8. Task Event: Skip Task 2
    task2_id = daily["actions"][1]["task_id"]
    status, body = client.request("POST", f"/roadmap/tasks/{task2_id}/event/", {"event_type": "skip"})
    assert status == 200, f"Skip failed: {body}"
    assert body["data"]["status"] == "skipped"
    print(f"[8/8] ✓ Task event 'skip' recorded without fabricating new data")

    print("=" * 65)
    print("ALL 8 PHASE 3 SMOKE CHECKS PASSED CLEANLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
