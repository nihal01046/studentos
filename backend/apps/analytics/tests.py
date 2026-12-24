import datetime
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.analytics.engine import (
    compute_streaks,
    compute_velocity_metrics,
    record_student_daily_activity,
)
from apps.analytics.models import DailyRollup, StudentStreak
from apps.students.models import StudentProfile


class AnalyticsEngineUnitTests(TestCase):
    def test_compute_streaks_consecutive(self):
        today = datetime.date(2026, 11, 24)
        active_dates = [
            today - datetime.timedelta(days=i) for i in range(5)
        ]  # 5 consecutive days ending today
        res = compute_streaks(active_dates, today=today)
        self.assertEqual(res["current_streak"], 5)
        self.assertEqual(res["longest_streak"], 5)
        self.assertEqual(res["total_active_days"], 5)

    def test_compute_streaks_broken(self):
        today = datetime.date(2026, 11, 24)
        active_dates = [
            datetime.date(2026, 11, 10),
            datetime.date(2026, 11, 11),
            datetime.date(2026, 11, 12),
            # Gap
            today,
        ]
        res = compute_streaks(active_dates, today=today)
        self.assertEqual(res["current_streak"], 1)
        self.assertEqual(res["longest_streak"], 3)
        self.assertEqual(res["total_active_days"], 4)

    def test_compute_velocity_metrics_rate(self):
        today = datetime.date(2026, 11, 24)
        user = User.objects.create_user(email="velocity_u@example.com", password="Pass123!Password")
        profile, _ = StudentProfile.objects.get_or_create(user=user)

        r1 = DailyRollup.objects.create(
            student=profile,
            date=today - datetime.timedelta(days=2),
            tasks_completed=3,
            tasks_skipped=1,
            minutes_studied=60,
        )
        r2 = DailyRollup.objects.create(
            student=profile,
            date=today - datetime.timedelta(days=1),
            tasks_completed=2,
            tasks_skipped=0,
            minutes_studied=45,
        )

        res = compute_velocity_metrics([r1, r2], today=today)
        self.assertEqual(res["velocity_7d"]["tasks_completed"], 5)
        self.assertEqual(res["velocity_7d"]["minutes_studied"], 105)
        # 5 completed / 6 attempts = 83.3%
        self.assertEqual(res["completion_rate_pct"], 83.3)


class AnalyticsAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="analytics_student@example.com",
            password="StrongPassword123!",
            first_name="Analytics",
            last_name="Tester",
        )
        self.profile, _ = StudentProfile.objects.get_or_create(user=self.user)
        self.client.force_authenticate(user=self.user)

        # Other user
        self.other_user = User.objects.create_user(
            email="other_analytics@example.com",
            password="StrongPassword123!",
        )
        self.other_profile, _ = StudentProfile.objects.get_or_create(user=self.other_user)

    def test_get_overview_empty(self):
        res = self.client.get("/api/v1/analytics/overview/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertIn("streaks", data)
        self.assertIn("velocity", data)
        self.assertIn("current_readiness", data)
        self.assertEqual(data["streaks"]["current_streak"], 0)

    def test_log_activity_and_verify_streak(self):
        today = datetime.date.today()
        payload = {
            "date": today.isoformat(),
            "minutes_studied": 75,
            "tasks_completed": 2,
            "dsa_solved": 1,
        }
        res = self.client.post("/api/v1/analytics/log-activity/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]

        self.assertEqual(data["rollup"]["minutes_studied"], 75)
        self.assertEqual(data["rollup"]["tasks_completed"], 2)
        self.assertEqual(data["streak"]["current_streak"], 1)
        self.assertEqual(data["streak"]["total_active_days"], 1)

    def test_get_activity_calendar(self):
        today = datetime.date.today()
        DailyRollup.objects.create(
            student=self.profile,
            date=today,
            tasks_completed=1,
            minutes_studied=30,
        )

        res = self.client.get("/api/v1/analytics/activity/?days=14")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["minutes_studied"], 30)

    def test_log_activity_validation_unauth_and_duplicate_day(self):
        today = datetime.date.today().isoformat()

        # 1. Invalid negative minutes -> 400
        res_bad = self.client.post(
            "/api/v1/analytics/log-activity/",
            {"date": today, "minutes_studied": -10},
            format="json",
        )
        self.assertEqual(res_bad.status_code, status.HTTP_400_BAD_REQUEST)

        # 2. Duplicate same-day activity logs accumulate cleanly on single rollup record
        res1 = self.client.post(
            "/api/v1/analytics/log-activity/",
            {"date": today, "minutes_studied": 30, "tasks_completed": 1},
            format="json",
        )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        res2 = self.client.post(
            "/api/v1/analytics/log-activity/",
            {"date": today, "minutes_studied": 45, "tasks_completed": 2},
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        rollup = res2.json()["data"]["rollup"]
        self.assertEqual(rollup["minutes_studied"], 75)
        self.assertEqual(rollup["tasks_completed"], 3)
        self.assertEqual(DailyRollup.objects.filter(student=self.profile).count(), 1)

        # 3. Unauthenticated request -> 401
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.post("/api/v1/analytics/log-activity/", {"minutes_studied": 20}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
