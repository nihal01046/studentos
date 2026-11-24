"""
Résumé & ATS Analysis Tests
Verifies résumé creation, ATS scoring, section detection, and cross-user isolation.
"""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.careers.models import JobRole, JobRoleSkill, Skill
from apps.resumes.analyzer import analyze_resume_content
from apps.resumes.models import Resume
from apps.students.models import StudentProfile

User = get_user_model()


class ResumeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

        # User A
        self.user_a = User.objects.create_user(
            email="resume_student_a@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_a = self.user_a.profile

        # User B
        self.user_b = User.objects.create_user(
            email="resume_student_b@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_b = self.user_b.profile

        # Target Role & Skills
        self.py_skill = Skill.objects.create(name="Python", slug="python", category="language")
        self.role = JobRole.objects.create(slug="backend-developer", title="Backend Developer", family="backend")
        JobRoleSkill.objects.create(role=self.role, skill=self.py_skill, required_level=80, weight=2.0)

    def test_deterministic_ats_analyzer(self):
        """Pure ATS analyzer computes section completeness, metrics, and keyword coverage."""
        sample_resume = """
        Aarav Sharma
        Email: aarav.sharma@example.com | Phone: +91 9876543210 | Kochi, Kerala

        Summary
        Results-driven B.Tech Computer Science student seeking Backend Developer roles.

        Education
        B.Tech in Computer Science and Engineering, Model Engineering College, CGPA: 8.7 (2022 - 2026).

        Technical Skills
        Languages: Python, JavaScript, SQL
        Frameworks: Django, Next.js
        Databases: PostgreSQL

        Projects
        1. StudentOS Career Platform
        - Architected high-performance Django REST backend serving 500+ requests per second.
        - Reduced API latency by 35% through database index optimization and connection pooling.
        """

        analysis = analyze_resume_content(sample_resume, {}, self.role)
        self.assertGreaterEqual(analysis["ats_score"], 70)
        self.assertIn("Python", analysis["breakdown"]["keyword_coverage"]["matched_skills"])
        self.assertGreaterEqual(analysis["breakdown"]["metric_density"]["metric_count"], 2)

    def test_resume_creation_and_analysis_endpoint(self):
        """Creating a résumé stores ats_score and ats_feedback."""
        self.client.force_authenticate(user=self.user_a)

        payload = {
            "title": "Software Engineering Resume",
            "raw_content": "Aarav Sharma | aarav@example.com | +91 9876543210\nEducation: B.Tech CS\nSkills: Python, Django\nProjects: Built API for 100+ users.",
        }
        res = self.client.post("/api/v1/resumes/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(res.json()["data"]["ats_score"])

        resume_id = res.json()["data"]["id"]
        # Fetch analysis detail
        analysis_res = self.client.get(f"/api/v1/resumes/{resume_id}/analysis/")
        self.assertEqual(analysis_res.status_code, status.HTTP_200_OK)
        self.assertIn("breakdown", analysis_res.json()["data"])

    def test_cross_user_isolation(self):
        """User B cannot view User A's résumé."""
        resume = Resume.objects.create(profile=self.profile_a, title="User A Resume", raw_content="Private")

        self.client.force_authenticate(user=self.user_b)
        res = self.client.get(f"/api/v1/resumes/{resume.id}/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
