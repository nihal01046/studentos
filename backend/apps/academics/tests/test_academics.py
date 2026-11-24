"""
Academics & Exam Planner Tests
Verifies subjects, assignments, exams, upcoming deadlines, and cross-user isolation.
"""

from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.academics.models import Assignment, Exam, Subject, SubjectUnit
from apps.academics.planner import generate_exam_revision_plan, get_upcoming_deadlines
from apps.students.models import StudentProfile

User = get_user_model()


class AcademicsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

        # User A
        self.user_a = User.objects.create_user(
            email="academic_student_a@example.com",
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
            email="academic_student_b@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_b = self.user_b.profile
        self.profile_b.save()

        # Subjects for User A
        self.subj_dbms = Subject.objects.create(
            profile=self.profile_a,
            name="Database Management Systems",
            code="CS301",
            semester=5,
            credits=4,
            color="#3b82f6",
        )
        SubjectUnit.objects.create(subject=self.subj_dbms, title="Unit 1: Relational Algebra", order=1)
        SubjectUnit.objects.create(subject=self.subj_dbms, title="Unit 2: SQL & Normalization", order=2)
        SubjectUnit.objects.create(subject=self.subj_dbms, title="Unit 3: Transactions & Indexing", order=3)

    def test_subject_crud(self):
        """User can list and create subjects."""
        self.client.force_authenticate(user=self.user_a)

        res = self.client.get("/api/v1/academics/subjects/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.json()["data"]), 1)

        # Create new subject
        payload = {"name": "Operating Systems", "code": "CS302", "semester": 5, "credits": 4}
        res_post = self.client.post("/api/v1/academics/subjects/", payload, format="json")
        self.assertEqual(res_post.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_post.json()["data"]["name"], "Operating Systems")

    def test_assignments_and_exams(self):
        """User can add assignments and exams and view upcoming deadlines."""
        self.client.force_authenticate(user=self.user_a)
        today = date.today()

        # Add Assignment due in 2 days -> critical
        asgn_res = self.client.post(
            "/api/v1/academics/assignments/",
            {
                "subject_id": str(self.subj_dbms.id),
                "title": "DBMS Lab 3 Queries",
                "due_date": (today + timedelta(days=2)).isoformat(),
                "max_marks": 20,
            },
            format="json",
        )
        self.assertEqual(asgn_res.status_code, status.HTTP_201_CREATED)

        # Add Exam in 5 days -> high
        exam_res = self.client.post(
            "/api/v1/academics/exams/",
            {
                "subject_id": str(self.subj_dbms.id),
                "title": "Midterm Internal 1",
                "exam_date": (today + timedelta(days=5)).isoformat(),
                "target_marks": 85,
            },
            format="json",
        )
        self.assertEqual(exam_res.status_code, status.HTTP_201_CREATED)

        # Fetch upcoming deadlines
        deadlines_res = self.client.get("/api/v1/academics/deadlines/")
        self.assertEqual(deadlines_res.status_code, status.HTTP_200_OK)
        deadlines = deadlines_res.json()["data"]
        self.assertEqual(len(deadlines), 2)
        # Assignment in 2 days should be first and marked critical
        self.assertEqual(deadlines[0]["type"], "assignment")
        self.assertEqual(deadlines[0]["urgency"], "critical")
        # Exam in 5 days should be second and marked high
        self.assertEqual(deadlines[1]["type"], "exam")
        self.assertEqual(deadlines[1]["urgency"], "high")

    def test_exam_revision_planner(self):
        """Generates deterministic revision schedule for upcoming exam."""
        self.client.force_authenticate(user=self.user_a)
        today = date.today()

        exam = Exam.objects.create(
            subject=self.subj_dbms,
            title="University End Sem",
            exam_date=today + timedelta(days=7),
            target_marks=90,
        )

        plan = generate_exam_revision_plan(str(exam.id), self.profile_a)
        self.assertEqual(plan["exam_title"], "University End Sem")
        self.assertEqual(plan["days_remaining"], 7)
        self.assertEqual(len(plan["schedule"]), 7)

    def test_cross_user_isolation(self):
        """User B cannot view or delete User A's academic subject."""
        self.client.force_authenticate(user=self.user_b)
        url = f"/api/v1/academics/subjects/{self.subj_dbms.id}/"
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        res_del = self.client.delete(url)
        self.assertEqual(res_del.status_code, status.HTTP_404_NOT_FOUND)
