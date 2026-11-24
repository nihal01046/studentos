"""
Interview Simulator, AI Mentor, and DSA Tests
Verifies interview simulation dialogue, rubrics, DSA track, and grounded citations.
"""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.careers.models import JobRole, JobRoleSkill, Skill
from apps.interviews.models import DSAPracticeProblem, DSASubmission, InterviewMessage, InterviewSession
from apps.interviews.rubrics import evaluate_interview_session, generate_grounded_mentor_advice
from apps.students.models import StudentProfile

User = get_user_model()


class InterviewTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

        # User A
        self.user_a = User.objects.create_user(
            email="interview_student_a@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_a = self.user_a.profile

        # User B
        self.user_b = User.objects.create_user(
            email="interview_student_b@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_b = self.user_b.profile

        # Role & DSA Problem
        self.role = JobRole.objects.create(slug="backend-developer", title="Backend Developer", family="backend")
        self.problem = DSAPracticeProblem.objects.create(
            title="Continuous Window Unique Metric Count",
            slug="unique-metric-window",
            difficulty="medium",
            topic="Sliding Window",
            description="Find length of longest unique substring.",
        )

    def test_interview_session_and_message_flow(self):
        """User can start session, exchange replies, and evaluate rubric."""
        self.client.force_authenticate(user=self.user_a)

        # 1. Start session
        res_start = self.client.post("/api/v1/interviews/", {"interview_type": "technical"}, format="json")
        self.assertEqual(res_start.status_code, status.HTTP_201_CREATED)
        session_id = res_start.json()["data"]["id"]
        # Verify initial interviewer message was generated
        self.assertEqual(len(res_start.json()["data"]["messages"]), 1)
        self.assertEqual(res_start.json()["data"]["messages"][0]["role"], "interviewer")

        # 2. Candidate sends reply
        reply_payload = {
            "content": (
                "To handle high throughput with low latency, I would implement a layered architecture. "
                "At the ingress layer, a load balancer routes traffic across stateless application containers. "
                "I would place a Redis in-memory cache in front of PostgreSQL to serve frequent reads with sub-millisecond latency. "
                "For heavy writes, asynchronous task queues like Celery decouple non-blocking database writes."
            )
        }
        res_msg = self.client.post(f"/api/v1/interviews/{session_id}/messages/", reply_payload, format="json")
        self.assertEqual(res_msg.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_msg.json()["data"]["role"], "interviewer")

        # 3. Evaluate rubric
        res_eval = self.client.post(f"/api/v1/interviews/{session_id}/evaluate/", format="json")
        self.assertEqual(res_eval.status_code, status.HTTP_200_OK)
        eval_data = res_eval.json()["data"]
        self.assertGreaterEqual(eval_data["overall_score"], 60)
        self.assertIn("technical_depth", eval_data["rubric_breakdown"])

    def test_dsa_submission(self):
        """User can list problems and submit solution code."""
        self.client.force_authenticate(user=self.user_a)

        res_list = self.client.get("/api/v1/dsa/problems/")
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res_list.json()["data"]), 1)

        # Submit code
        sub_payload = {
            "problem_id": str(self.problem.id),
            "code": "def longest_unique_window(s):\n    seen = set()\n    return len(s)",
            "language": "python",
        }
        res_sub = self.client.post("/api/v1/dsa/submissions/", sub_payload, format="json")
        self.assertEqual(res_sub.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res_sub.json()["data"]["passed"])

    def test_mentor_chat_with_grounded_citations(self):
        """AI Mentor response includes citations citing student's actual role and readiness numbers."""
        self.client.force_authenticate(user=self.user_a)

        res = self.client.post("/api/v1/mentor/chat/", {"message": "Am I ready for placement interviews?"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertIn("advice", data)
        self.assertIn("citations", data)
        self.assertGreaterEqual(len(data["citations"]), 2)
        # Assert citations reference real metrics
        citation_labels = [c["label"] for c in data["citations"]]
        self.assertIn("Readiness Score", citation_labels)

    def test_cross_user_isolation(self):
        """User B cannot view or evaluate User A's interview session."""
        session = InterviewSession.objects.create(profile=self.profile_a, title="Private Interview")

        self.client.force_authenticate(user=self.user_b)
        res = self.client.get(f"/api/v1/interviews/{session.id}/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
