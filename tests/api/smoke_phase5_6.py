"""
StudentOS Phase 5 & 6 Smoke Verification Script
Tests Resume ATS analysis, readiness engine loop, verified jobs matching, and application funnel.
"""

import json
import time
import urllib.request
import urllib.error
from http.cookiejar import CookieJar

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
    print("StudentOS Phase 5 & 6 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 1. Fetch CSRF token
    status, body = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF failed: {body}"
    print("[1/7] ✓ CSRF token acquired")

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
    print(f"[2/7] ✓ Registered student user: {email}")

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
    print(f"[3/7] ✓ Resume saved & ATS score computed: {resume['ats_score']}/100")

    # 4. Verify Readiness Engine Incorporated Resume Component
    status, body = client.request("GET", "/readiness/")
    assert status == 200, f"Readiness failed: {body}"
    read_data = body["data"]
    resume_comp = read_data["components"]["resume"]
    assert resume_comp["status"] == "measured", f"Expected measured, got {resume_comp['status']}"
    assert resume_comp["score"] == resume["ats_score"]
    print(f"[4/7] ✓ Readiness engine loop closed: resume component is now measured at {resume_comp['score']}/100")

    # 5. Fetch Verified Jobs & Verify Honest Response
    status, body = client.request("GET", "/jobs/")
    assert status == 200, f"Jobs list failed: {body}"
    jobs = body["data"]
    assert isinstance(jobs, list), f"Expected list from /jobs/, got {type(jobs)}"
    for i in range(len(jobs) - 1):
        assert jobs[i]["match_score"] >= jobs[i + 1]["match_score"]
        assert jobs[i].get("is_demo") is False, "Demo jobs must never be returned as verified production listings"
    print(f"[5/7] ✓ Jobs endpoint verified cleanly: {len(jobs)} real verified opening(s) returned")

    # 6. Check Applications & Funnel Stats
    if len(jobs) > 0:
        top_job_id = jobs[0]["id"]
        status, body = client.request(
            "POST",
            "/jobs/applications/",
            {"job_id": top_job_id, "status": "applied", "notes": "Applied on verified portal"},
        )
        assert status == 201, f"Application create failed: {body}"
        assert body["data"]["status"] == "applied"
        print(f"[6/7] ✓ Tracked application created for job '{jobs[0]['title']}'")
    else:
        status, body = client.request("GET", "/jobs/applications/")
        assert status == 200 and body["data"] == []
        print("[6/7] ✓ Honest empty job state verified (no fake seeded jobs)")

    # 7. Check Application Funnel Stats
    status, body = client.request("GET", "/jobs/applications/funnel/")
    assert status == 200, f"Funnel failed: {body}"
    funnel = body["data"]
    expected_total = 1 if len(jobs) > 0 else 0
    assert funnel["applied"] == expected_total
    assert funnel["total"] == expected_total
    print(f"[7/7] ✓ Funnel statistics verified: {funnel['applied']} applied of {funnel['total']} total")

    print("=" * 65)
    print("ALL 7 PHASE 5 & 6 SMOKE CHECKS PASSED CLEANLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
