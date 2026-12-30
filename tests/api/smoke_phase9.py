"""
GO StudentOS Phase 9 Smoke Verification Script
Tests Analytics, Daily Rollups, Streak Tracking, 7d/30d Velocity Metrics,
and Activity Calendar Matrix.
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


def run_smoke():
    print("=" * 65)
    print("GO StudentOS Phase 9 — Automated API Smoke Verification")
    print("=" * 65)

    client = HttpClient()

    # 1. Acquire CSRF
    status, csrf_data = client.request("GET", "/auth/csrf/")
    assert status == 200, f"CSRF fetch failed: {csrf_data}"

    email = f"phase9_tester_{int(time.time())}@example.com"
    password = "SecurePassword123!"

    print(f"\n[1/7] Registering & logging in tester {email}...")
    status, reg_data = client.request("POST", "/auth/register/", {
        "email": email,
        "password": password,
        "password_confirm": password,
        "first_name": "Velocity",
        "last_name": "Tracker",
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

    print("\n[2/7] Checking initial empty analytics overview...")
    status, over_data = client.request("GET", "/analytics/overview/")
    assert status == 200, f"Overview fetch failed: {over_data}"
    streaks = over_data["data"]["streaks"]
    assert streaks["current_streak"] == 0, f"Expected 0 initial streak, got {streaks['current_streak']}"
    assert streaks["total_active_days"] == 0
    print("  -> Initial state verified: 0 days streak, 0 active days.")

    print("\n[3/7] Logging today's study activity (60m, 2 tasks, 1 DSA)...")
    today = datetime.date.today()
    status, log_data = client.request("POST", "/analytics/log-activity/", {
        "date": today.isoformat(),
        "minutes_studied": 60,
        "tasks_completed": 2,
        "dsa_solved": 1,
    })
    assert status == 200, f"Log activity failed: {log_data}"
    assert log_data["data"]["rollup"]["minutes_studied"] == 60
    assert log_data["data"]["streak"]["current_streak"] == 1
    print("  -> Activity recorded: Streak incremented to 1 day.")

    print("\n[4/7] Backlogging yesterday's session to verify consecutive multi-day streak...")
    yesterday = today - datetime.timedelta(days=1)
    status, log2_data = client.request("POST", "/analytics/log-activity/", {
        "date": yesterday.isoformat(),
        "minutes_studied": 45,
        "tasks_completed": 1,
        "dsa_solved": 0,
    })
    assert status == 200, f"Log activity yesterday failed: {log2_data}"
    new_streak = log2_data["data"]["streak"]["current_streak"]
    assert new_streak == 2, f"Expected 2-day consecutive streak, got {new_streak}"
    print("  -> Consecutive streak confirmed: 2 days.")

    print("\n[5/7] Verifying 30-day activity matrix calendar...")
    status, cal_data = client.request("GET", "/analytics/activity/?days=30")
    assert status == 200, f"Activity calendar failed: {cal_data}"
    rollups = cal_data["data"]
    assert len(rollups) >= 2, f"Expected at least 2 rollups, got {len(rollups)}"
    print(f"  -> Activity matrix returned {len(rollups)} active day entries.")

    print("\n[6/7] Verifying 7d and 30d deterministic velocity metrics...")
    status, over2_data = client.request("GET", "/analytics/overview/")
    assert status == 200, f"Second overview fetch failed: {over2_data}"
    velocity = over2_data["data"]["velocity"]
    assert velocity["velocity_7d"]["tasks_completed"] == 3
    assert velocity["velocity_7d"]["minutes_studied"] == 105
    assert velocity["velocity_7d"]["dsa_solved"] == 1
    assert velocity["completion_rate_pct"] == 100.0
    print(f"  -> 7-Day Velocity: {velocity['velocity_7d']['tasks_completed']} tasks, {velocity['velocity_7d']['minutes_studied']} mins, {velocity['velocity_7d']['dsa_solved']} DSA.")
    print(f"  -> Execution Reliability: {velocity['completion_rate_pct']}%")

    print("\n[7/7] Verifying readiness pacing assessment...")
    pacing = velocity["pacing_status"]
    note = velocity["trajectory_note"]
    assert len(pacing) > 0 and len(note) > 0
    print(f"  -> Pacing Assessment: '{pacing}'")
    print(f"  -> Trajectory Note: '{note}'")

    print("\n" + "=" * 65)
    print("ALL 7 PHASE 9 SMOKE CHECKS PASSED PERFECTLY!")
    print("=" * 65)


if __name__ == "__main__":
    run_smoke()
