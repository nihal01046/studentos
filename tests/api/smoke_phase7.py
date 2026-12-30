"""
GO StudentOS Phase 7 Smoke Verification Script
Tests Technical Interview Simulator, Deterministic Rubric Scoring, DSA Problem Tracker,
and Grounded AI Mentor Conversations with Readiness component feedback.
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
    print("GO StudentOS Phase 7 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 0. Acquire CSRF
    status, csrf_data = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF fetch failed: {csrf_data}"

    email = f"phase7_tester_{int(time.time())}@example.com"
    password = "SecurePassword123!"

    print(f"\n[1/8] Registering & logging in tester {email}...")
    status, reg_data = client.request("POST", "/auth/register/", {
        "email": email,
        "password": password,
        "password_confirm": password,
        "first_name": "Interview",
        "last_name": "Candidate",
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
    print("  -> Logged in successfully with session.")

    # Set primary goal
    status, goal_data = client.request("PUT", "/careers/goal/", {
        "role_slug": "backend-developer",
        "notes": "Targeting backend software engineering roles",
    })
    assert status == 200, f"Set goal failed: {goal_data}"

    print("\n[2/8] Creating Technical Interview Session for Python Backend...")
    status, session_data = client.request("POST", "/interviews/", {
        "interview_type": "technical",
    })
    assert status == 201, f"Create interview session failed: {session_data}"
    session_id = session_data["data"]["id"]
    print(f"  -> Interview session created: {session_id}")

    print("\n[3/8] Sending candidate response to interview question...")
    status, msg_data = client.request("POST", f"/interviews/{session_id}/messages/", {
        "content": (
            "In Django, we use select_related for forward ForeignKey relationships to perform an SQL JOIN, "
            "and prefetch_related for reverse ForeignKeys or ManyToMany relationships using separate queries "
            "and in-memory aggregation. To optimize database queries, we always index foreign keys, use pagination, "
            "and profile using django-debug-toolbar to eliminate N+1 queries with O(1) memory lookup."
        ),
    })
    assert status == 201, f"Post message failed: {msg_data}"
    assert "content" in msg_data["data"], "Missing follow-up question in response"
    print("  -> Candidate response accepted; follow-up question generated.")

    print("\n[4/8] Completing interview session & verifying deterministic rubrics...")
    status, complete_data = client.request("POST", f"/interviews/{session_id}/evaluate/", {})
    assert status == 200, f"Complete session failed: {complete_data}"
    tech_score = complete_data["data"]["technical_score"]
    comm_score = complete_data["data"]["communication_score"]
    breakdown = complete_data["data"]["rubric_breakdown"]
    assert float(tech_score) > 0, "Technical score must be computed"
    assert float(comm_score) > 0, "Communication score must be computed"
    assert "technical_depth" in breakdown and "communication_clarity" in breakdown
    print(f"  -> Session completed! Tech Score: {tech_score}, Comm Score: {comm_score}")
    print(f"  -> Assessment: {breakdown['technical_depth']['assessment']}")

    print("\n[5/8] Fetching DSA Problem Challenges...")
    status, dsa_list = client.request("GET", "/dsa/problems/")
    assert status == 200, f"Fetch DSA problems failed: {dsa_list}"
    problems = dsa_list["data"]["results"] if "results" in dsa_list["data"] else dsa_list["data"]
    assert len(problems) >= 5, f"Expected seeded DSA problems, found {len(problems)}"
    print(f"  -> Listed {len(problems)} seeded engineering problem challenges.")

    target_problem = problems[0]
    problem_id = target_problem["id"]
    print(f"\n[6/8] Verifying honest DSA judge submission checks for '{target_problem['title']}'...")
    status_empty, empty_data = client.request("POST", "/dsa/submissions/", {
        "problem_id": problem_id,
        "code": "   ",
        "language": "python",
    })
    assert status_empty == 400, f"Empty submission should return 400, got {status_empty}: {empty_data}"

    status, sub_data = client.request("POST", "/dsa/submissions/", {
        "problem_id": problem_id,
        "code": "def solve(nums, target):\n    seen = {}\n    for i, num in enumerate(nums):\n        comp = target - num\n        if comp in seen:\n            return [seen[comp], i]\n        seen[num] = i\n    return []",
        "language": "python",
    })
    assert status in (201, 503), f"Expected 201 (sandbox available) or 503 (Judge unavailable), got {status}: {sub_data}"
    if status == 503:
        print("  -> Verified honest 503 SERVICE_UNAVAILABLE (no fake passed=True/runtime_ms=38).")
    else:
        print(f"  -> Isolated sandbox evaluated submission: status={sub_data['data']['status']}, passed={sub_data['data']['passed']}.")

    print("\n[7/8] Starting Grounded AI Mentor Conversation...")
    status, mentor_msg = client.request("POST", "/mentor/chat/", {
        "message": "What should I focus on next to improve my placement readiness for a backend engineer role?",
    })
    assert status == 200, f"Post mentor message failed: {mentor_msg}"
    mentor_reply = mentor_msg["data"]["advice"]
    citations = mentor_msg["data"]["citations"]
    assert len(mentor_reply) > 50, "Mentor reply too short or missing content"
    assert len(citations) >= 4, "Expected grounded citations"
    print("  -> Mentor responded with grounded advice:")
    print(f"     \"{mentor_reply[:140]}...\"")
    print(f"  -> Citations verified: {[c['label'] for c in citations]}")

    print("\n[8/8] Verifying Readiness engine incorporates Interview score without faking DSA when judge unavailable...")
    status, readiness_data = client.request("GET", "/readiness/")
    assert status == 200, f"Readiness fetch failed: {readiness_data}"
    read_data = readiness_data["data"]
    components = read_data["components"]
    assert components["interview"]["status"] == "measured", f"Interview status should be measured, got {components['interview']}"
    assert components["dsa"]["status"] == "insufficient_data", f"DSA status should stay insufficient_data when judge is unavailable, got {components['dsa']}"
    assert float(components["interview"]["score"]) == float(tech_score)
    print(f"  -> Readiness overall score: {read_data['score']}/100 ({read_data['confidence']} confidence)")
    print(f"  -> Interview component: {components['interview']['score']} (status: {components['interview']['status']})")
    print(f"  -> DSA component: {components['dsa']['score']} (status: {components['dsa']['status']})")

    print("\n" + "=" * 65)
    print("ALL 8 PHASE 7 SMOKE CHECKS PASSED PERFECTLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
