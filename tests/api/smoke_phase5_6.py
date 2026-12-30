"""
GO StudentOS Phase 5 Smoke Verification Script
Tests Resume ATS analysis and readiness engine loop.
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
    print("GO StudentOS Phase 5 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 1. Fetch CSRF token
    status, body = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF failed: {body}"
    print("[1/5] ✓ CSRF token acquired")

    # 2. Register User
    email = f"phase56_student_{int(time.time())}@example.com"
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
    print(f"[2/5] ✓ Registered and verified student user: {email}")

    # Login to establish session
    status, body = client.request(
        "POST",
        "/auth/login/",
        {"email": email, "password": password},
    )
    assert status == 200, f"Login failed: {body}"
    client.update_csrf_from_cookies()
    print("      ✓ Authenticated session established")

    # Set Goal to Backend Developer
    client.request("PUT", "/careers/goal/", {"role_slug": "backend-developer"})

    # 3. Create Resume with Content
    resume_payload = {
        "title": "Aarav Backend Resume",
        "raw_content": (
            "Aarav Sharma | aarav@example.com | +91 9876543210 | Kochi\n"
            "Summary: B.Tech Computer Science graduate aiming for Backend Developer roles.\n"
            "Education: B.Tech CS, Model Engineering College, CGPA: 8.7 (2022-2026)\n"
            "Skills: Python, Django, PostgreSQL, Docker, Git\n"
            "Projects: Built API backend handling 500+ requests/sec with 35% reduced latency."
        ),
    }
    status, body = client.request("POST", "/resumes/", resume_payload)
    assert status == 201, f"Resume create failed: {body}"
    resume = body["data"]
    assert resume["ats_score"] is not None
    assert resume["ats_score"] >= 60
    print(f"[3/5] ✓ Resume saved & ATS score computed: {resume['ats_score']}/100")

    # 4. Verify Readiness Engine Incorporated Resume Component
    status, body = client.request("GET", "/readiness/")
    assert status == 200, f"Readiness failed: {body}"
    read_data = body["data"]
    resume_comp = read_data["components"]["resume"]
    assert resume_comp["status"] == "measured", f"Expected measured, got {resume_comp['status']}"
    assert resume_comp["score"] == resume["ats_score"]
    print(f"[4/5] ✓ Readiness engine loop closed: resume component is now measured at {resume_comp['score']}/100")

    # 5. Confirm /jobs/ endpoints were removed cleanly (404)
    status, _ = client.request("GET", "/jobs/")
    assert status == 404, f"Expected 404 for removed /jobs/ endpoint, got {status}"
    print("[5/5] ✓ Verified Jobs API confirmed removed (404)")

    print("=" * 65)
    print("ALL 5 PHASE 5 SMOKE CHECKS PASSED CLEANLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
