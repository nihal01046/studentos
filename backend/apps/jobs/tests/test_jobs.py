"""
Verified Jobs & Applications Tests
Verifies job listing with student match scores, application tracker, and funnel stats.
"""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.careers.models import JobRole, Skill, StudentSkill
from apps.jobs.models import JobApplication, VerifiedJob
from apps.students.models import StudentProfile

User = get_user_model()


class JobsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

        # User A
        self.user_a = User.objects.create_user(
            email="job_student_a@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_a = self.user_a.profile

        # Skills
        self.skill_py = Skill.objects.create(name="Python", slug="python", category="language")
        self.skill_dj = Skill.objects.create(name="Django", slug="django", category="framework")
        self.skill_sql = Skill.objects.create(name="PostgreSQL", slug="postgresql", category="database")

        # Student A has Python (80%) and Django (70%)
        StudentSkill.objects.create(profile=self.profile_a, skill=self.skill_py, level=80, provenance="self")
        StudentSkill.objects.create(profile=self.profile_a, skill=self.skill_dj, level=70, provenance="quiz")

        # Job
        self.job = VerifiedJob.objects.create(
            title="Backend Engineer",
            company_name="Acme Corp",
            location="Bengaluru",
            work_mode="hybrid",
            salary_min=Decimal("800000.00"),
            salary_max=Decimal("1200000.00"),
            source_verified=True,
            description="Building APIs.",
        )
        self.job.skills_required.add(self.skill_py, self.skill_dj, self.skill_sql)

    def test_job_listing_with_match_score(self):
        """Job listing computes and sorts by student match score."""
        self.client.force_authenticate(user=self.user_a)

        res = self.client.get("/api/v1/jobs/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        jobs = res.json()["data"]
        self.assertGreater(len(jobs), 0)
        # Match score should reflect demonstrated skills
        job_item = next(j for j in jobs if j["id"] == str(self.job.id))
        self.assertGreater(job_item["match_score"], 40)

    def test_job_application_lifecycle_and_funnel(self):
        """User can save and update application status, reflected in funnel stats."""
        self.client.force_authenticate(user=self.user_a)

        # 1. Save job
        res_save = self.client.post(
            "/api/v1/jobs/applications/",
            {"job_id": str(self.job.id), "status": "saved", "notes": "Applied on company portal"},
            format="json",
        )
        self.assertEqual(res_save.status_code, status.HTTP_201_CREATED)
        app_id = res_save.json()["data"]["id"]

        # 2. Advance to 'applied'
        res_patch = self.client.patch(
            f"/api/v1/jobs/applications/{app_id}/",
            {"status": "applied"},
            format="json",
        )
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_patch.json()["data"]["status"], "applied")

        # 3. Check funnel stats
        funnel_res = self.client.get("/api/v1/jobs/applications/funnel/")
        self.assertEqual(funnel_res.status_code, status.HTTP_200_OK)
        funnel = funnel_res.json()["data"]
        self.assertEqual(funnel["applied"], 1)
        self.assertEqual(funnel["total"], 1)

    def test_demo_jobs_excluded_from_verified_listings(self):
        """Demo jobs must never appear on verified production job listings."""
        demo_job = VerifiedJob.objects.create(
            title="DEMO DATA — NOT A REAL JOB",
            company_name="Example Corp",
            location="Bengaluru",
            work_mode="remote",
            source_verified=False,
            is_demo=True,
            description="Demo only.",
        )
        self.client.force_authenticate(user=self.user_a)
        res = self.client.get("/api/v1/jobs/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        returned_ids = [j["id"] for j in res.json()["data"]]
        self.assertNotIn(str(demo_job.id), returned_ids)
        self.assertEqual(self.client.get(f"/api/v1/jobs/{demo_job.id}/").status_code, status.HTTP_404_NOT_FOUND)

    def test_tpo_and_admin_verified_job_portal_rbac_and_scoping(self):
        """Students are denied; TPOs post/manage only for own college; Admins post global or scoped jobs."""
        from apps.careers.models import JobRole
        from apps.students.models import ReferenceCollege

        JobRole.objects.get_or_create(
            slug="backend-developer",
            defaults={"title": "Backend Developer", "family": "backend", "is_active": True},
        )
        college_a = ReferenceCollege.objects.create(name="College Alpha", city="Pune", state="Maharashtra")
        college_b = ReferenceCollege.objects.create(name="College Beta", city="Chennai", state="Tamil Nadu")

        tpo_a = User.objects.create_user(email="tpoa_jobs@example.com", password="StrongPassword123!", role="tpo")
        tpo_a_prof, _ = StudentProfile.objects.get_or_create(user=tpo_a)
        tpo_a_prof.college = college_a
        tpo_a_prof.save()

        student_a = User.objects.create_user(email="studa_jobs@example.com", password="StrongPassword123!", role="student")
        stud_a_prof, _ = StudentProfile.objects.get_or_create(user=student_a)
        stud_a_prof.college = college_a
        stud_a_prof.save()

        student_b = User.objects.create_user(email="studb_jobs@example.com", password="StrongPassword123!", role="student")
        stud_b_prof, _ = StudentProfile.objects.get_or_create(user=student_b)
        stud_b_prof.college = college_b
        stud_b_prof.save()

        admin_u = User.objects.create_user(email="admin_jobs@example.com", password="StrongPassword123!", role="admin")
        StudentProfile.objects.get_or_create(user=admin_u)

        payload = {
            "title": "Campus Backend Engineer",
            "company_name": "Campus Hiring Partner",
            "role_slug": "backend-developer",
            "location": "Pune",
            "work_mode": "onsite",
            "salary_min": "600000.00",
            "salary_max": "900000.00",
            "description": "College campus placement job.",
            "skills_required_slugs": ["python", "django"],
        }

        # Unauthenticated -> 401
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.post("/api/v1/jobs/", payload, format="json").status_code, status.HTTP_401_UNAUTHORIZED)

        # Student -> 403
        self.client.force_authenticate(user=student_a)
        self.assertEqual(self.client.post("/api/v1/jobs/", payload, format="json").status_code, status.HTTP_403_FORBIDDEN)

        # TPO A cannot publish global or cross-college job -> 403
        self.client.force_authenticate(user=tpo_a)
        self.assertEqual(
            self.client.post("/api/v1/jobs/", {**payload, "is_global": True}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post("/api/v1/jobs/", {**payload, "college_id": college_b.id}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Invalid salary range -> 400
        bad_sal = self.client.post(
            "/api/v1/jobs/",
            {**payload, "salary_min": "900000.00", "salary_max": "400000.00"},
            format="json",
        )
        self.assertEqual(bad_sal.status_code, status.HTTP_400_BAD_REQUEST)

        # TPO A creates job scoped to College A -> 201
        res_created = self.client.post("/api/v1/jobs/", payload, format="json")
        self.assertEqual(res_created.status_code, status.HTTP_201_CREATED)
        job_id = res_created.json()["data"]["id"]
        self.assertEqual(res_created.json()["data"]["college_id"], college_a.id)
        self.assertFalse(res_created.json()["data"]["is_demo"])

        # Student A sees it; Student B cannot see or apply -> 404
        self.client.force_authenticate(user=student_a)
        self.assertEqual(self.client.get(f"/api/v1/jobs/{job_id}/").status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=student_b)
        self.assertFalse(any(j["id"] == job_id for j in self.client.get("/api/v1/jobs/").json()["data"]))
        self.assertEqual(self.client.get(f"/api/v1/jobs/{job_id}/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.post("/api/v1/jobs/applications/", {"job_id": job_id, "status": "applied"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Admin can create global verified job, TPO A patches/archives College A job -> 200 / 204
        self.client.force_authenticate(user=tpo_a)
        self.assertEqual(
            self.client.patch(f"/api/v1/jobs/{job_id}/", {"location": "Pune Hybrid"}, format="json").status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(self.client.delete(f"/api/v1/jobs/{job_id}/").status_code, status.HTTP_204_NO_CONTENT)
        self.client.force_authenticate(user=student_a)
        self.assertEqual(self.client.get(f"/api/v1/jobs/{job_id}/").status_code, status.HTTP_404_NOT_FOUND)

        self.client.force_authenticate(user=admin_u)
        res_global = self.client.post("/api/v1/jobs/", {**payload, "is_global": True}, format="json")
        self.assertEqual(res_global.status_code, status.HTTP_201_CREATED)
        global_id = res_global.json()["data"]["id"]
        self.client.force_authenticate(user=student_b)
        self.assertEqual(self.client.get(f"/api/v1/jobs/{global_id}/").status_code, status.HTTP_200_OK)
