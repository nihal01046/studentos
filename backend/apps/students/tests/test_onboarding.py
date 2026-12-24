from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.students.models import StudentProfile

User = get_user_model()


class OnboardingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(email="onboarding@college.edu", password="Password123!")
        self.profile, _ = StudentProfile.objects.get_or_create(user=self.user)
        self.client.force_authenticate(user=self.user)

        self.onboarding_url = "/api/v1/profile/onboarding/"
        self.step_url = "/api/v1/profile/onboarding/step/"
        self.complete_url = "/api/v1/profile/onboarding/complete/"

    def test_get_onboarding_returns_15_steps_and_deferred_labels(self):
        res = self.client.get(self.onboarding_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        data = body["data"]

        self.assertEqual(data["total_steps"], 15)
        self.assertFalse(data["is_completed"])
        self.assertEqual(len(data["steps"]), 15)

        # Step 13 & Step 15 now reflect live implemented modules cleanly (not deferred)
        step_13 = next(s for s in data["steps"] if s["number"] == 13)
        self.assertFalse(step_13["deferred"])
        self.assertNotIn("Arrives in Phase", step_13["deferred_note"] or "")

        step_15 = next(s for s in data["steps"] if s["number"] == 15)
        self.assertFalse(step_15["deferred"])
        self.assertNotIn("Arrives in Phase", step_15["deferred_note"] or "")

    def test_onboarding_refuses_completion_when_required_steps_missing(self):
        """
        Prove that onboarding refuses completion while a required step is missing
        and returns the exact missing step numbers and titles.
        """
        res = self.client.post(self.complete_url)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        body = res.json()
        self.assertFalse(body["success"])
        self.assertEqual(body["error"]["code"], "VALIDATION_ERROR")

        details = body["error"]["details"]
        self.assertIn("missing_steps", details)
        self.assertIn(1, details["missing_steps"])  # Personal
        self.assertIn(2, details["missing_steps"])  # Education
        self.assertIn(3, details["missing_steps"])  # Skills
        self.assertIn(4, details["missing_steps"])  # Interests
        self.assertIn(5, details["missing_steps"])  # Target Role

        # Must not demand deferred steps (13, 15) as required for completion
        self.assertNotIn(13, details["missing_steps"])
        self.assertNotIn(15, details["missing_steps"])

    def test_onboarding_step_progression_and_completion(self):
        # Step 1: Personal info
        res1 = self.client.post(
            self.step_url,
            {
                "step": 1,
                "data": {
                    "first_name": "Rohan",
                    "last_name": "Sharma",
                    "state": "Kerala",
                    "city": "Kochi",
                },
            },
            format="json",
        )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual(self.user.first_name, "Rohan")
        self.assertEqual(self.profile.city, "Kochi")

        # Step 2: Education
        res2 = self.client.post(
            self.step_url,
            {
                "step": 2,
                "data": {
                    "college_name": "Cochin University of Science and Technology",
                    "course": "BTech",
                    "branch": "Computer Science",
                    "current_year": 3,
                },
            },
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)

        # Still missing 3, 4, 5
        res_comp_early = self.client.post(self.complete_url)
        self.assertEqual(res_comp_early.status_code, status.HTTP_400_BAD_REQUEST)
        body_early = res_comp_early.json()
        self.assertEqual(body_early["error"]["details"]["missing_steps"], [3, 4, 5])

        # Step 3: Skills
        res3 = self.client.post(
            self.step_url,
            {"step": 3, "data": {"skills": [{"name": "Python", "level": 70}]}},
            format="json",
        )
        self.assertEqual(res3.status_code, status.HTTP_200_OK)

        # Step 4: Interests
        res4 = self.client.post(
            self.step_url,
            {"step": 4, "data": {"interests": ["Backend Systems", "Distributed Systems"]}},
            format="json",
        )
        self.assertEqual(res4.status_code, status.HTTP_200_OK)

        # Step 5: Target Role
        res5 = self.client.post(
            self.step_url,
            {"step": 5, "data": {"target_role": "Backend Developer"}},
            format="json",
        )
        self.assertEqual(res5.status_code, status.HTTP_200_OK)

        # All required steps 1..5 are now complete -> complete_onboarding should succeed!
        res_complete = self.client.post(self.complete_url)
        self.assertEqual(res_complete.status_code, status.HTTP_200_OK)
        body_complete = res_complete.json()
        self.assertTrue(body_complete["success"])

        self.profile.refresh_from_db()
        self.assertTrue(self.profile.onboarding_completed)
        self.assertIsNotNone(self.profile.onboarding_completed_at)

        # Verify Step 3 persisted StudentSkill and Step 5 persisted CareerGoal in DB
        from apps.careers.models import CareerGoal, StudentSkill

        student_skill = StudentSkill.objects.filter(profile=self.profile, deleted_at__isnull=True).first()
        self.assertIsNotNone(student_skill)
        self.assertEqual(student_skill.skill.name, "Python")
        self.assertEqual(student_skill.level, 70)

        goal = CareerGoal.objects.filter(profile=self.profile, is_primary=True).first()
        self.assertIsNotNone(goal)
        self.assertEqual(goal.role.title, "Backend Developer")
