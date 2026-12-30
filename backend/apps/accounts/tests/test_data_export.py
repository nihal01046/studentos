from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.careers.models import Skill, StudentSkill
from apps.github_portfolio.social_models import ConsentRecord, LinkedProfile
from apps.resumes.models import Resume
from apps.students.models import StudentProfile

User = get_user_model()


class DataExportTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_a = User.objects.create_user(
            email="export_a@example.com",
            password="StrongPassword123!",
            first_name="Asha",
            last_name="Verma",
        )
        self.profile_a, _ = StudentProfile.objects.get_or_create(user=self.user_a)
        self.profile_a.course = "btech"
        self.profile_a.save()

        self.user_b = User.objects.create_user(
            email="export_b@example.com",
            password="StrongPassword123!",
            first_name="Private",
            last_name="Other",
        )
        self.profile_b, _ = StudentProfile.objects.get_or_create(user=self.user_b)

        skill_py, _ = Skill.objects.get_or_create(slug="python", defaults={"name": "Python", "category": "language"})
        StudentSkill.objects.create(profile=self.profile_a, skill=skill_py, level=75, provenance="self")
        StudentSkill.objects.create(profile=self.profile_b, skill=skill_py, level=99, provenance="quiz")

        Resume.objects.create(
            profile=self.profile_a,
            title="Asha Backend Resume",
            raw_content="Python Django REST API experience.",
            ats_score=78,
        )
        Resume.objects.create(
            profile=self.profile_b,
            title="Other User Secret Resume",
            raw_content="Confidential B",
            ats_score=80,
        )

        ConsentRecord.objects.create(user=self.user_a, provider="github", notice_version="2")
        LinkedProfile.objects.create(
            user=self.user_a,
            provider="github",
            data={"username": "asha-dev", "avatar": "", "public_repos": 4, "skills": ["python"]},
        )
        LinkedProfile.objects.create(
            user=self.user_b,
            provider="github",
            data={"username": "other-dev", "avatar": "", "public_repos": 1, "skills": []},
        )

    def test_unauthenticated_export_returns_401(self):
        res = self.client.get("/api/v1/auth/export/")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_export_returns_only_own_records_without_secrets(self):
        self.client.force_authenticate(user=self.user_a)
        res = self.client.get("/api/v1/auth/export/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        payload = res.json()["data"]
        self.assertEqual(payload["account"]["email"], "export_a@example.com")
        self.assertNotIn("password", payload["account"])
        self.assertEqual(len(payload["skills"]), 1)
        self.assertEqual(payload["skills"][0]["slug"], "python")
        self.assertEqual(len(payload["resumes"]), 1)
        self.assertEqual(payload["resumes"][0]["title"], "Asha Backend Resume")
        self.assertEqual(len(payload["linked_accounts"]), 1)
        self.assertEqual(payload["linked_accounts"][0]["data"]["username"], "asha-dev")
        self.assertEqual(len(payload["consent_records"]), 1)

        serialized = str(payload)
        self.assertNotIn("export_b@example.com", serialized)
        self.assertNotIn("Other User Secret Resume", serialized)
        self.assertNotIn("other-dev", serialized)
