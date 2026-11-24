import datetime
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.institutional.aggregators import (
    compute_cohort_readiness_distribution,
    compute_cohort_skill_gaps,
    get_system_admin_metrics,
)
from apps.institutional.models import CollegePlacementDrive, DriveApplication
from apps.students.models import ReferenceCollege, StudentProfile


class InstitutionalAggregatorUnitTests(TestCase):
    def test_empty_cohort_distribution(self):
        res = compute_cohort_readiness_distribution(college_id=999999)
        self.assertEqual(res["total_students"], 0)
        self.assertTrue(res["small_sample_warning"])
        self.assertEqual(res["average_readiness"], 0.0)

    def test_admin_system_metrics(self):
        metrics = get_system_admin_metrics()
        self.assertIn("total_users", metrics)
        self.assertIn("total_students", metrics)
        self.assertIn("total_resumes_analyzed", metrics)
        self.assertIn("total_verified_jobs", metrics)


class InstitutionalAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="college_tester@example.com",
            password="StrongPassword123!",
            first_name="College",
            last_name="Student",
        )
        self.college = ReferenceCollege.objects.create(
            name="Delhi Technological University",
            state="Delhi",
            city="New Delhi",
        )
        self.profile, _ = StudentProfile.objects.get_or_create(user=self.user)
        self.profile.college = self.college
        self.profile.course = "btech"
        self.profile.save()
        self.client.force_authenticate(user=self.user)

    def test_get_college_cohort(self):
        res = self.client.get("/api/v1/college/cohort/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertEqual(data["college_name"], "Delhi Technological University")
        self.assertIn("distribution", data)
        self.assertIn("top_skill_gaps", data)

    def test_create_and_apply_placement_drive(self):
        # 1. Create drive
        drive_payload = {
            "company_name": "Acme Systems India",
            "role_title": "Associate Backend Engineer",
            "drive_date": (datetime.date.today() + datetime.timedelta(days=14)).isoformat(),
            "eligible_courses": ["btech", "mca"],
            "minimum_readiness_score": 60.0,
            "package_lpa": 12.5,
            "description": "On-campus placement drive for software engineers.",
        }
        res = self.client.post("/api/v1/college/drives/", drive_payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        drive_id = res.json()["data"]["id"]

        # 2. List drives
        res = self.client.get("/api/v1/college/drives/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res.json()["data"]), 1)

        # 3. Apply for drive
        res = self.client.post(f"/api/v1/college/drives/{drive_id}/apply/", {"notes": "Interested in backend roles."}, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.json()["data"]["status"], "applied")

    def test_admin_metrics(self):
        res = self.client.get("/api/v1/admin/metrics/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertGreaterEqual(data["total_users"], 1)
        self.assertGreaterEqual(data["total_students"], 1)
