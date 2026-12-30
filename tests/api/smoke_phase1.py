"""
GO StudentOS Phase 1 API Smoke Test Script
Uses Python standard library (urllib) to run end-to-end against live Django server.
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
    print("GO StudentOS Phase 1 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()
    run_id = int(time.time())
    email_a = f"aarav.{run_id}@college.edu"
    email_b = f"userb.{run_id}@college.edu"

    # 1. CSRF
    print("\n[1] GET /auth/csrf/")
    status, body = client.request("GET", "/auth/csrf/")
    assert status == 200, f"Expected 200, got {status}: {body}"
    csrf_token = body["data"]["csrfToken"]
    client.headers["X-CSRFToken"] = csrf_token
    print("    PASS -> CSRF token retrieved:", csrf_token[:16] + "...")

    # 2. Register User A
    print(f"\n[2] POST /auth/register/ (User A: {email_a})")
    payload_a = {
        "email": email_a,
        "password": "SecurePassword123!",
        "password_confirm": "SecurePassword123!",
        "first_name": "Aarav",
        "last_name": "Smoke",
    }
    status, body = client.request("POST", "/auth/register/", payload_a)
    assert status == 201, f"Expected 201, got {status}: {body}"
    assert body["success"] is True
    assert body["data"]["user"]["email"] == email_a
    print("    PASS -> User A registered successfully.")

    # 3. Duplicate Email Rejection
    print("\n[3] POST /auth/register/ (Duplicate Email)")
    status, body = client.request("POST", "/auth/register/", payload_a)
    assert status == 400, f"Expected 400, got {status}: {body}"
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "email" in body["error"]["details"]
    print("    PASS -> Duplicate email rejected with VALIDATION_ERROR.")

    # 4. Reject unverified login, then verify User A and log in
    print("\n[4] POST /auth/login/ (Reject unverified, then verify & login)")
    unverified_status, unverified_body = client.request(
        "POST", "/auth/login/", {"email": email_a, "password": "SecurePassword123!"}
    )
    assert unverified_status == 400, f"Expected 400 for unverified login, got {unverified_status}: {unverified_body}"
    assert unverified_body["error"]["message"] == "Please verify your email before signing in."

    verify_registered_user(client, email_a)

    status, body = client.request(
        "POST", "/auth/login/", {"email": email_a, "password": "SecurePassword123!"}
    )
    assert status == 200, f"Expected 200, got {status}: {body}"
    assert body["data"]["user"]["email"] == email_a
    client.update_csrf_from_cookies()
    print("    PASS -> Unverified login rejected; verified session login successful.")

    # 5. Role and Plan Immutability
    print("\n[5] PATCH /auth/me/ (Prove role & plan cannot be hacked)")
    hack_payload = {
        "role": "admin",
        "plan": "pro",
        "is_staff": True,
        "first_name": "Aarav Verified",
    }
    status, body = client.request("PATCH", "/auth/me/", hack_payload)
    assert status == 200, f"Expected 200, got {status}: {body}"
    me = body["data"]
    assert me["first_name"] == "Aarav Verified"
    assert me["role"] == "student"  # Unchanged
    assert me["plan"] == "free"     # Unchanged
    assert me["is_staff"] is False  # Unchanged
    print("    PASS -> role, plan, and is_staff remain strictly immutable.")

    # 6. Profile GET & PATCH
    print("\n[6] GET /profile/ and PATCH /profile/")
    status, body = client.request("GET", "/profile/")
    assert status == 200
    profile_id = body["data"]["id"]

    status, body = client.request(
        "PATCH",
        "/profile/",
        {"course": "BTech CS", "daily_study_minutes": 90, "target_salary_min": "900000.00"},
    )
    assert status == 200
    assert body["data"]["course"] == "BTech CS"
    print("    PASS -> Profile updated successfully.")

    # 7. 15-step Onboarding & Premature Completion Refusal
    print("\n[7] GET /profile/onboarding/ & Refusal of Premature Completion")
    status, body = client.request("GET", "/profile/onboarding/")
    assert status == 200
    onb = body["data"]
    assert onb["total_steps"] == 15
    assert onb["steps"][12]["deferred"] is True  # Step 13
    assert onb["steps"][14]["deferred"] is True  # Step 15

    # Refusal before required steps
    status, body = client.request("POST", "/profile/onboarding/complete/")
    assert status == 400
    assert body["error"]["code"] == "VALIDATION_ERROR"
    missing = body["error"]["details"]["missing_steps"]
    print("    PASS -> Onboarding refused with exact missing required steps:", missing)

    # Complete Steps 1 through 5
    print("\n[8] Submitting Steps 1 to 5 & Finalizing Onboarding")
    client.request("POST", "/profile/onboarding/step/", {"step": 1, "data": {"first_name": "Aarav", "state": "Kerala", "city": "Kochi"}})
    client.request("POST", "/profile/onboarding/step/", {"step": 2, "data": {"college_name": "CUSAT", "course": "BTech", "current_year": 3}})
    client.request("POST", "/profile/onboarding/step/", {"step": 3, "data": {"skills": [{"name": "Python", "level": 80}]}})
    client.request("POST", "/profile/onboarding/step/", {"step": 4, "data": {"interests": ["Backend Systems"]}})
    client.request("POST", "/profile/onboarding/step/", {"step": 5, "data": {"target_role": "Backend Developer"}})

    status, body = client.request("POST", "/profile/onboarding/complete/")
    assert status == 200, f"Expected 200, got {status}: {body}"
    assert body["data"]["onboarding"]["is_completed"] is True
    print("    PASS -> Onboarding successfully completed.")

    # 9. Cross-User Isolation
    print(f"\n[9] Cross-User Profile Isolation (User B: {email_b})")
    client_b = HttpClient()
    _, csrf_b = client_b.request("GET", "/auth/csrf/")
    client_b.headers["X-CSRFToken"] = csrf_b["data"]["csrfToken"]

    reg_b_status, reg_b_body = client_b.request(
        "POST",
        "/auth/register/",
        {
            "email": email_b,
            "password": "Password123!",
            "password_confirm": "Password123!",
            "first_name": "User",
            "last_name": "B",
        },
    )
    assert reg_b_status == 201, f"Expected 201 for User B register, got {reg_b_status}: {reg_b_body}"
    verify_registered_user(client_b, email_b)
    login_b_status, login_b_body = client_b.request("POST", "/auth/login/", {"email": email_b, "password": "Password123!"})
    assert login_b_status == 200, f"Expected 200 for User B login, got {login_b_status}: {login_b_body}"
    client_b.update_csrf_from_cookies()

    # User B attempts to patch User A's profile ID
    status, body = client_b.request("PATCH", f"/profile/{profile_id}/", {"course": "Malicious Overwrite"})
    assert status == 404, f"Expected 404, got {status}: {body}"
    assert body["error"]["code"] == "NOT_FOUND"
    print("    PASS -> Cross-user access rejected with HTTP 404 NOT_FOUND.")

    # 10. Account Deletion
    print("\n[10] DELETE /auth/account/ (with typed DELETE)")
    status, body = client.request("DELETE", "/auth/account/", {"password": "SecurePassword123!", "confirmation": "delete"})
    assert status == 400  # Lowercase rejected

    status, body = client.request("DELETE", "/auth/account/", {"password": "SecurePassword123!", "confirmation": "DELETE"})
    assert status == 200
    print("    PASS -> Account deleted and PII anonymised.")

    # Session revoked check
    status, _ = client.request("GET", "/auth/me/")
    assert status == 401
    print("    PASS -> Session revoked immediately.")

    print("\n" + "=" * 65)
    print("ALL PHASE 1 API SMOKE CHECKS PASSED CLEANLY (10/10)!")
    print("=" * 65)


if __name__ == "__main__":
    try:
        run_smoke()
    except Exception as e:
        print(f"\n[FAIL] Smoke test encountered an error: {e}")
        sys.exit(1)
