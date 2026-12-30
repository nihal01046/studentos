"""
Careers and Readiness API Tests
Tests endpoints, authentication, isolation, idempotency, and honesty contract.
"""

from datetime import date
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.careers.models import (
    CareerGoal,
    JobRole,
    JobRoleSkill,
    ReadinessSnapshot,
    Skill,
    StudentSkill,
)
from apps.students.models import StudentProfile

User = get_user_model()


class CareersApiTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

        # User A
        self.user_a = User.objects.create_user(
            email="student.a@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_a = self.user_a.profile
        self.profile_a.course = "btech"
        self.profile_a.current_year = 3
        self.profile_a.save()

        # User B
        self.user_b = User.objects.create_user(
            email="student.b@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_b = self.user_b.profile
        self.profile_b.course = "bca"
        self.profile_b.current_year = 2
        self.profile_b.save()

        # Reference skills
        self.skill_py = Skill.objects.create(name="Python", slug="python", category="language")
        self.skill_dj = Skill.objects.create(name="Django", slug="django", category="framework")
        self.skill_sql = Skill.objects.create(name="PostgreSQL", slug="postgresql", category="database")

        # Job role
        self.role_be = JobRole.objects.create(
            slug="backend-developer",
            title="Backend Developer",
            family="backend",
            is_active=True,
        )
        JobRoleSkill.objects.create(
            role=self.role_be,
            skill=self.skill_py,
            required_level=80,
            weight=2.0,
            is_core=True,
        )
        JobRoleSkill.objects.create(
            role=self.role_be,
            skill=self.skill_dj,
            required_level=75,
            weight=1.5,
            is_core=True,
        )

    def test_unauthenticated_endpoints_return_401(self):
        """Unauthenticated requests must return HTTP 401."""
        endpoints = [
            ("get", "/api/v1/skills/mine/"),
            ("get", "/api/v1/careers/roles/"),
            ("get", "/api/v1/careers/goal/"),
            ("get", "/api/v1/careers/gaps/"),
            ("get", "/api/v1/readiness/"),
            ("post", "/api/v1/readiness/snapshot/"),
            ("get", "/api/v1/readiness/history/"),
        ]
        for method, path in endpoints:
            res = getattr(self.client, method)(path)
            self.assertEqual(
                res.status_code,
                status.HTTP_401_UNAUTHORIZED,
                f"Expected 401 for {method.upper()} {path}, got {res.status_code}",
            )

    def test_skills_mine_flow(self):
        """User can list and bulk-update their skills."""
        self.client.force_authenticate(user=self.user_a)

        # Initial skills are empty
        res = self.client.get("/api/v1/skills/mine/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["data"], [])

        # Bulk update
        payload = {
            "skills": [
                {"skill_slug": "python", "level": 70, "provenance": "self"},
                {"skill_slug": "postgresql", "level": 60, "provenance": "quiz"},
            ]
        }
        res_put = self.client.put("/api/v1/skills/mine/", payload, format="json")
        self.assertEqual(res_put.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_put.json()["data"]), 2)

        # User B should still have 0 skills
        self.client.force_authenticate(user=self.user_b)
        res_b = self.client.get("/api/v1/skills/mine/")
        self.assertEqual(len(res_b.json()["data"]), 0)

    def test_career_goal_and_profile_sync(self):
        """Setting career goal sets primary goal and updates profile target_job_role."""
        self.client.force_authenticate(user=self.user_a)

        # Set goal
        payload = {"role_slug": "backend-developer", "notes": "Aiming for product companies"}
        res = self.client.put("/api/v1/careers/goal/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["data"]["role"]["slug"], "backend-developer")

        # Verify profile target_job_role_title was synced
        self.profile_a.refresh_from_db()
        self.assertEqual(self.profile_a.target_job_role_title, self.role_be.title)

    def test_gap_analysis_and_readiness_honesty(self):
        """Gap analysis and readiness score must conform to honesty rules."""
        self.client.force_authenticate(user=self.user_a)

        # Set goal
        self.client.put("/api/v1/careers/goal/", {"role_slug": "backend-developer"}, format="json")

        # Empty skills -> match score 0, unmeasured components prior 50.0
        res_gaps = self.client.get("/api/v1/careers/gaps/")
        self.assertEqual(res_gaps.status_code, status.HTTP_200_OK)
        self.assertEqual(res_gaps.json()["data"]["match_score"], 0.0)
        self.assertEqual(res_gaps.json()["data"]["summary"]["actionable_gaps"], 2)

        # Check readiness has confidence and unmeasured prior
        res_readiness = self.client.get("/api/v1/readiness/")
        self.assertEqual(res_readiness.status_code, status.HTTP_200_OK)
        data = res_readiness.json()["data"]
        self.assertIn("overall_score", data)
        self.assertIn("confidence", data)
        self.assertEqual(data["components"]["resume"]["status"], "insufficient_data")
        self.assertEqual(data["components"]["resume"]["score"], 50)

    def test_readiness_snapshot_idempotency(self):
        """Calling snapshot creation multiple times in the same day must update the existing record."""
        self.client.force_authenticate(user=self.user_a)

        res1 = self.client.post("/api/v1/readiness/snapshot/")
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        snap1_id = res1.json()["data"]["id"]

        res2 = self.client.post("/api/v1/readiness/snapshot/")
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        snap2_id = res2.json()["data"]["id"]

        self.assertEqual(snap1_id, snap2_id)
        self.assertEqual(ReadinessSnapshot.objects.filter(profile=self.profile_a).count(), 1)

    def test_skill_catalog_and_delete_flow(self):
        """Authenticated user can list catalog skills and soft-delete their own skill; cross-user delete returns 404."""
        unauth = APIClient()
        self.assertEqual(unauth.get("/api/v1/careers/skills/").status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.user_a)
        res_cat = self.client.get("/api/v1/careers/skills/")
        self.assertEqual(res_cat.status_code, status.HTTP_200_OK)
        slugs = [s["slug"] for s in res_cat.json()["data"]]
        self.assertIn("python", slugs)

        StudentSkill.objects.create(profile=self.profile_a, skill=self.skill_py, level=75, provenance="self")

        # User B cannot delete User A's skill
        self.client.force_authenticate(user=self.user_b)
        self.assertEqual(self.client.delete("/api/v1/skills/mine/python/").status_code, status.HTTP_404_NOT_FOUND)

        # User A can delete their own skill cleanly
        self.client.force_authenticate(user=self.user_a)
        res_del = self.client.delete("/api/v1/skills/mine/python/")
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(StudentSkill.objects.filter(profile=self.profile_a, deleted_at__isnull=True).count(), 0)

    def test_timed_skill_quiz_verification_flow(self):
        """Quiz does not expose answers; passing awards quiz provenance, failing does not, tokens are single-use and user-bound."""
        from django.core import signing

        unauth = APIClient()
        self.assertEqual(unauth.get("/api/v1/skills/quiz/python/").status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.user_a)
        q_res = self.client.get("/api/v1/skills/quiz/python/")
        self.assertEqual(q_res.status_code, status.HTTP_200_OK)
        qdata = q_res.json()["data"]
        self.assertEqual(len(qdata["questions"]), 4)
        for q in qdata["questions"]:
            self.assertNotIn("correct_index", q)
        token = qdata["quiz_token"]

        # Cross-user submission rejected -> 400
        self.client.force_authenticate(user=self.user_b)
        res_cross = self.client.post(
            "/api/v1/skills/quiz/python/submit/",
            {"quiz_token": token, "answers": [0, 0, 0, 0]},
            format="json",
        )
        self.assertEqual(res_cross.status_code, status.HTTP_400_BAD_REQUEST)

        # User A fails when answering all wrong -> passed=False, no StudentSkill created
        self.client.force_authenticate(user=self.user_a)
        res_fail = self.client.post(
            "/api/v1/skills/quiz/python/submit/",
            {"quiz_token": token, "answers": [0, 0, 1, 0]},
            format="json",
        )
        self.assertEqual(res_fail.status_code, status.HTTP_200_OK)
        self.assertFalse(res_fail.json()["data"]["passed"])
        self.assertEqual(res_fail.json()["data"]["score"], 0)
        self.assertFalse(
            StudentSkill.objects.filter(profile=self.profile_a, skill=self.skill_py, deleted_at__isnull=True).exists()
        )

        # Token reuse rejected -> 400
        res_reuse = self.client.post(
            "/api/v1/skills/quiz/python/submit/",
            {"quiz_token": token, "answers": [1, 2, 0, 1]},
            format="json",
        )
        self.assertEqual(res_reuse.status_code, status.HTTP_400_BAD_REQUEST)

        # Fresh quiz passed -> StudentSkill awarded with provenance='quiz' and deterministic score
        token_2 = self.client.get("/api/v1/skills/quiz/python/").json()["data"]["quiz_token"]
        correct_answers = signing.loads(token_2, salt="skill-quiz")["correct"]
        res_pass = self.client.post(
            "/api/v1/skills/quiz/python/submit/",
            {"quiz_token": token_2, "answers": correct_answers},
            format="json",
        )
        self.assertEqual(res_pass.status_code, status.HTTP_200_OK)
        pdata = res_pass.json()["data"]
        self.assertTrue(pdata["passed"])
        self.assertEqual(pdata["score"], 100)
        ss = StudentSkill.objects.get(profile=self.profile_a, skill=self.skill_py, deleted_at__isnull=True)
        self.assertEqual(ss.provenance, "quiz")
        self.assertEqual(ss.level, 100)
