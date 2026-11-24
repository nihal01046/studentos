from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.students.models import StudentProfile

User = get_user_model()


class ProfileTests(TestCase):
    def setUp(self):
        self.client_a = APIClient()
        self.client_b = APIClient()

        self.user_a = User.objects.create_user(email="usera@college.edu", password="Password123!")
        self.user_b = User.objects.create_user(email="userb@college.edu", password="Password123!")

        self.profile_a, _ = StudentProfile.objects.get_or_create(user=self.user_a)
        self.profile_b, _ = StudentProfile.objects.get_or_create(user=self.user_b)

        self.client_a.force_authenticate(user=self.user_a)
        self.client_b.force_authenticate(user=self.user_b)

        self.profile_url = "/api/v1/profile/"

    def test_get_profile_happy_path(self):
        res = self.client_a.get(self.profile_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        payload = res.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["id"], str(self.profile_a.id))
        self.assertEqual(payload["data"]["email"], "usera@college.edu")

    def test_patch_profile_happy_path(self):
        payload = {
            "course": "BTech CS",
            "branch": "Computer Science & Engineering",
            "current_year": 3,
            "target_salary_min": "800000.00",
            "target_salary_max": "1400000.00",
            "daily_study_minutes": 90,
        }
        res = self.client_a.patch(self.profile_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        self.profile_a.refresh_from_db()
        self.assertEqual(self.profile_a.course, "BTech CS")
        self.assertEqual(self.profile_a.current_year, 3)
        self.assertEqual(self.profile_a.target_salary_min, Decimal("800000.00"))
        self.assertEqual(self.profile_a.daily_study_minutes, 90)

    def test_user_a_cannot_patch_user_b_profile_returns_404(self):
        """
        Prove cross-user isolation: User A cannot patch or access User B's profile.
        Any attempt to touch User B's profile ID returns HTTP 404 NOT_FOUND.
        """
        cross_user_url = f"/api/v1/profile/{self.profile_b.id}/"
        payload = {"course": "Malicious Course Update"}

        res = self.client_a.patch(cross_user_url, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        body = res.json()
        self.assertFalse(body["success"])
        self.assertEqual(body["error"]["code"], "NOT_FOUND")

        # Verify User B's profile is untouched
        self.profile_b.refresh_from_db()
        self.assertNotEqual(self.profile_b.course, "Malicious Course Update")
