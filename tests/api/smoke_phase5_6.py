"""
StudentOS Phase 5 & 6 Smoke Verification Script
Tests Résumé ATS analysis, readiness engine loop, verified jobs matching, and application funnel.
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

    # 3. Create Résumé with Content
    resume_payload = {
        "title": "Aarav Backend Résumé",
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
    print(f"[3/7] ✓ Résumé saved & ATS score computed: {resume['ats_score']}/100")

    # 4. Verify Readiness Engine Incorporated Résumé Component
    status, body = client.request("GET", "/readiness/")
    assert status == 200, f"Readiness failed: {body}"
    read_data = body["data"]
    resume_comp = read_data["components"]["resume"]
    assert resume_comp["status"] == "measured", f"Expected measured, got {resume_comp['status']}"
    assert resume_comp["score"] == resume["ats_score"]
    print(f"[4/7] ✓ Readiness engine loop closed: résumé component is now measured at {resume_comp['score']}/100")

    # 5. Fetch Verified Jobs & Verify Match Scoring
    status, body = client.request("GET", "/jobs/")
    assert status == 200, f"Jobs list failed: {body}"
    jobs = body["data"]
    assert len(jobs) >= 4, f"Expected seeded jobs, got {len(jobs)}"
    # Verify jobs are sorted by match score descending
    for i in range(len(jobs) - 1):
        assert jobs[i]["match_score"] >= jobs[i + 1]["match_score"]
    print(f"[5/7] ✓ Verified jobs retrieved: {len(jobs)} openings, sorted by match score (Top: {jobs[0]['match_score']}%)")

    # 6. Apply to Top Matched Job
    top_job_id = jobs[0]["id"]
    status, body = client.request(
        "POST",
        "/jobs/applications/",
        {"job_id": top_job_id, "status": "applied", "notes": "Applied on verified portal"},
    )
    assert status == 201, f"Application create failed: {body}"
    app_id = body["data"]["id"]
    assert body["data"]["status"] == "applied"
    print(f"[6/7] ✓ Tracked application created for job '{jobs[0]['title']}'")

    # 7. Check Application Funnel Stats
    status, body = client.request("GET", "/jobs/applications/funnel/")
    assert status == 200, f"Funnel failed: {body}"
    funnel = body["data"]
    assert funnel["applied"] == 1
    assert funnel["total"] == 1
    print(f"[7/7] ✓ Funnel statistics updated: {funnel['applied']} applied of {funnel['total']} total")

    print("=" * 65)
    print("ALL 7 PHASE 5 & 6 SMOKE CHECKS PASSED CLEANLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
