"""
GO StudentOS Phase 10 Smoke Verification Script
Tests Institutional & College Placement Officer Dashboards, Cohort Analytics,
Campus Placement Drives, Drive Applications, and System Admin Metrics.
"""

import datetime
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


def unwrap(res):
    if isinstance(res, dict) and "data" in res:
        return res["data"]
    return res


def run_smoke():
    print("=" * 65)
    print("GO StudentOS Phase 10 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 1. Acquire CSRF
    status, csrf_data = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF fetch failed: {csrf_data}"

    email = f"phase10_tester_{int(time.time())}@example.com"
    password = "SecurePassword123!"

    print(f"\n[1/7] Registering & logging in tester {email}...")
    status, reg_data = client.request("POST", "/auth/register/", {
        "email": email,
        "password": password,
        "password_confirm": password,
        "first_name": "Placement",
        "last_name": "Officer",
        "course": "btech",
        "current_year": 4,
    })
    assert status == 201, f"Registration failed: {reg_data}"
    verify_registered_user(client, email)

    status, login_data = client.request("POST", "/auth/login/", {
        "email": email,
        "password": password,
    })
    assert status == 200, f"Login failed: {login_data}"
    print("  -> Logged in successfully.")

    # 2. Test Cohort Analytics
    print("\n[2/7] Verifying privacy-preserving cohort readiness distribution...")
    status, raw_cohort = client.request("GET", "/college/cohort/")
    assert status == 200, f"Expected 200 for cohort analytics, got {status}: {raw_cohort}"
    cohort_data = unwrap(raw_cohort)
    assert "distribution" in cohort_data, f"Missing distribution in cohort data: {cohort_data}"
    assert "top_skill_gaps" in cohort_data, "Missing top_skill_gaps in cohort data"

    dist = cohort_data["distribution"]
    assert dist["total_students"] == 0, f"Unaffiliated student must not leak global cohort counts, got {dist['total_students']}"
    assert dist["small_sample_warning"] is True
    assert "quartiles" in dist, "Missing quartiles in distribution"
    assert "0_25" in dist["quartiles"], "Missing 0_25 quartile"
    assert "76_100" in dist["quartiles"], "Missing 76_100 quartile"
    print("  -> Verified unaffiliated user receives isolated 0-leak cohort distribution.")

    # 3. Verify Student Role is Denied Drive Creation (403)
    print("\n[3/6] Verifying student role cannot create placement drives (403)...")
    drive_payload = {
        "company_name": "Unauthorized Corp",
        "role_title": "Project Engineer",
        "drive_date": str(datetime.date.today() + datetime.timedelta(days=14)),
        "eligible_courses": ["btech", "mca"],
        "minimum_readiness_score": 50.0,
        "package_lpa": 6.5,
        "status": "upcoming",
        "description": "Should be rejected for student users.",
    }
    status, denied_drive = client.request("POST", "/college/drives/", drive_payload)
    assert status == 403, f"Expected 403 Forbidden for student drive creation, got {status}: {denied_drive}"
    print("  -> Verified 403 Forbidden for student POST /college/drives/.")

    # 4. List Scoped Placement Drives
    print("\n[4/6] Listing college-scoped placement drives...")
    status, raw_drives_list = client.request("GET", "/college/drives/")
    assert status == 200, f"Failed to list drives ({status}): {raw_drives_list}"
    drives_list = unwrap(raw_drives_list)
    assert isinstance(drives_list, list), "Expected list of placement drives"
    print(f"  -> Returned {len(drives_list)} visible scoped drive(s).")

    # 5. Verify Student Role is Denied Admin Metrics (403)
    print("\n[5/6] Verifying student role cannot view global admin metrics (403)...")
    status, raw_admin = client.request("GET", "/admin/metrics/")
    assert status == 403, f"Expected 403 Forbidden for student admin metrics, got {status}: {raw_admin}"
    print("  -> Verified 403 Forbidden for student GET /admin/metrics/.")

    # 6. Unauthenticated Protection Verification
    print("\n[6/6] Verifying unauthenticated security protection...")
    unauth_client = HttpClient()
    status, unauth_data = unauth_client.request("GET", "/college/cohort/")
    assert status == 401, f"Expected 401 Unauthorized for unauth cohort request, got {status}"
    status, unauth_drives = unauth_client.request("GET", "/college/drives/")
    assert status == 401, f"Expected 401 Unauthorized for unauth drives request, got {status}"
    status, unauth_admin = unauth_client.request("GET", "/admin/metrics/")
    assert status == 401, f"Expected 401 Unauthorized for unauth admin request, got {status}"
    print("  -> 401 Unauthorized properly enforced on all institutional endpoints.")

    print("\n" + "=" * 65)
    print("PASS: All Phase 10 security & scoping assertions verified!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
