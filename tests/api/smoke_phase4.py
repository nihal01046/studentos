"""
GO StudentOS Phase 4 Smoke Verification Script
Tests Academics, Subjects, Deadlines, and Exam Revision Planner.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import date, timedelta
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
    print("GO StudentOS Phase 4 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 1. Fetch CSRF token
    status, body = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF failed: {body}"
    print("[1/7] ✓ CSRF token acquired")

    # 2. Register User
    email = f"phase4_student_{int(time.time())}@example.com"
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
    print(f"[2/7] ✓ Registered and verified student user: {email}")

    # Login to establish session
    status, body = client.request(
        "POST",
        "/auth/login/",
        {"email": email, "password": password},
    )
    assert status == 200, f"Login failed: {body}"
    client.update_csrf_from_cookies()
    print("      ✓ Authenticated session established")

    # 3. Create Academic Subject
    subj_payload = {
        "name": "Database Management Systems",
        "code": "CS301",
        "semester": 5,
        "credits": 4,
        "color": "#3b82f6",
    }
    status, body = client.request("POST", "/academics/subjects/", subj_payload)
    assert status == 201, f"Subject create failed: {body}"
    subject_id = body["data"]["id"]
    print(f"[3/7] ✓ Academic subject created: {body['data']['name']} (ID: {subject_id})")

    # 4. Create Assignment Due in 2 Days (Critical urgency)
    today = date.today()
    asgn_payload = {
        "subject_id": subject_id,
        "title": "SQL Query Optimization Lab",
        "due_date": (today + timedelta(days=2)).isoformat(),
        "max_marks": 25,
    }
    status, body = client.request("POST", "/academics/assignments/", asgn_payload)
    assert status == 201, f"Assignment create failed: {body}"
    print(f"[4/7] ✓ Assignment scheduled for {asgn_payload['due_date']} (2 days left)")

    # 5. Create Exam in 6 Days (High urgency)
    exam_payload = {
        "subject_id": subject_id,
        "title": "Internal Assessment 1",
        "exam_date": (today + timedelta(days=6)).isoformat(),
        "target_marks": 85,
    }
    status, body = client.request("POST", "/academics/exams/", exam_payload)
    assert status == 201, f"Exam create failed: {body}"
    exam_id = body["data"]["id"]
    print(f"[5/7] ✓ Exam scheduled for {exam_payload['exam_date']} (6 days left)")

    # 6. Retrieve Upcoming Deadlines
    status, body = client.request("GET", "/academics/deadlines/")
    assert status == 200, f"Deadlines failed: {body}"
    deadlines = body["data"]
    assert len(deadlines) >= 2
    # Verify assignment is critical and exam is high
    asgn_item = next(d for d in deadlines if d["type"] == "assignment")
    exam_item = next(d for d in deadlines if d["type"] == "exam")
    assert asgn_item["urgency"] == "critical"
    assert exam_item["urgency"] == "high"
    print(f"[6/7] ✓ Unified deadlines returned {len(deadlines)} item(s) with correct urgency levels")

    # 7. Generate Deterministic Exam Revision Plan
    status, body = client.request("GET", f"/academics/exams/{exam_id}/plan/")
    assert status == 200, f"Exam plan failed: {body}"
    plan = body["data"]
    assert plan["exam_title"] == "Internal Assessment 1"
    assert len(plan["schedule"]) == 6
    print(f"[7/7] ✓ Deterministic revision plan generated ({len(plan['schedule'])} daily sessions)")

    print("=" * 65)
    print("ALL 7 PHASE 4 SMOKE CHECKS PASSED CLEANLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
