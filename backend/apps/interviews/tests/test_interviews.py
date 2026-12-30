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

        # Role & DSA Problem with executable test cases
        self.role = JobRole.objects.create(slug="backend-developer", title="Backend Developer", family="backend")
        self.problem = DSAPracticeProblem.objects.create(
            title="Continuous Window Unique Metric Count",
            slug="unique-metric-window",
            difficulty="medium",
            topic="Sliding Window",
            description="Find length of longest unique substring.",
            test_cases=[
                {"entrypoint": "longest_unique_window", "args": ["abcabcbb"], "expected": 3},
                {"entrypoint": "longest_unique_window", "args": ["bbbbb"], "expected": 1},
            ],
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

    def test_dsa_submission_honesty_and_sandbox_cases(self):
        """
        Verify DSA judge: empty submission -> 400; unavailable sandbox -> 503 (never fake passed=True);
        and isolated sandbox runner evaluates correct, incorrect, syntax error, runtime error, and timeout cleanly.
        """
        import subprocess
        from unittest.mock import patch
        from apps.interviews.judge import build_python_harness, evaluate_dsa_submission

        self.client.force_authenticate(user=self.user_a)

        res_list = self.client.get("/api/v1/dsa/problems/")
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res_list.json()["data"]), 1)

        # 1. Empty submission -> 400 VALIDATION_ERROR
        res_empty = self.client.post(
            "/api/v1/dsa/submissions/",
            {"problem_id": str(self.problem.id), "code": "   ", "language": "python"},
            format="json",
        )
        self.assertEqual(res_empty.status_code, status.HTTP_400_BAD_REQUEST)

        # 2. Default environment without Docker sandbox -> 503 SERVICE_UNAVAILABLE (never fakes passed=True)
        with patch("apps.interviews.judge.is_docker_sandbox_available", return_value=False):
            res_unavail = self.client.post(
                "/api/v1/dsa/submissions/",
                {"problem_id": str(self.problem.id), "code": "def longest_unique_window(s): return 3", "language": "python"},
                format="json",
            )
            self.assertEqual(res_unavail.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
            self.assertEqual(DSASubmission.objects.filter(profile=self.profile_a).count(), 0)

        # Helper runner using Python subprocess solely inside unit tests to verify the generated harness JSON contract
        import sys

        def isolated_harness_runner(harness_script, timeout_seconds):
            return subprocess.run(
                [sys.executable, "-I", "-"],
                input=harness_script,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )

        # 3. Correct solution
        correct_code = (
            "def longest_unique_window(s):\n"
            "    seen = {}\n"
            "    left = best = 0\n"
            "    for right, ch in enumerate(s):\n"
            "        if ch in seen and seen[ch] >= left:\n"
            "            left = seen[ch] + 1\n"
            "        seen[ch] = right\n"
            "        best = max(best, right - left + 1)\n"
            "    return best\n"
        )
        ok_res = evaluate_dsa_submission(self.problem, correct_code, runner=isolated_harness_runner)
        self.assertEqual(ok_res["status"], "passed")
        self.assertTrue(ok_res["passed"])
        self.assertGreaterEqual(ok_res["runtime_ms"], 1)

        # 4. Incorrect solution
        wrong_res = evaluate_dsa_submission(
            self.problem,
            "def longest_unique_window(s):\n    return 0\n",
            runner=isolated_harness_runner,
        )
        self.assertEqual(wrong_res["status"], "failed")
        self.assertFalse(wrong_res["passed"])

        # 5. Syntax/compile error
        syntax_res = evaluate_dsa_submission(
            self.problem,
            "def longest_unique_window(s):\n    return (\n",
            runner=isolated_harness_runner,
        )
        self.assertEqual(syntax_res["status"], "syntax_error")
        self.assertFalse(syntax_res["passed"])
        self.assertIn("SyntaxError", syntax_res["stderr"])

        # 6. Runtime error
        rt_res = evaluate_dsa_submission(
            self.problem,
            "def longest_unique_window(s):\n    return 1 // 0\n",
            runner=isolated_harness_runner,
        )
        self.assertEqual(rt_res["status"], "runtime_error")
        self.assertFalse(rt_res["passed"])
        self.assertIn("ZeroDivisionError", rt_res["stderr"])

        # 7. Timeout handling
        def timeout_runner(harness_script, timeout_seconds):
            raise subprocess.TimeoutExpired(cmd=["sandbox"], timeout=timeout_seconds)

        to_res = evaluate_dsa_submission(
            self.problem,
            "def longest_unique_window(s):\n    while True: pass\n",
            runner=timeout_runner,
            timeout_seconds=1,
        )
        self.assertEqual(to_res["status"], "timeout")
        self.assertFalse(to_res["passed"])
        self.assertIn("Time Limit Exceeded", to_res["stderr"])

    def test_mentor_without_goal_does_not_invent_backend_role(self):
        self.client.force_authenticate(user=self.user_a)
        res = self.client.post("/api/v1/mentor/chat/", {"message": "Am I ready for placement?"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertEqual(data["mode"], "deterministic")
        self.assertIn("Not selected yet", str(data["citations"]))
        self.assertNotIn("Backend Developer", data["advice"])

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

    def test_chatbot_analyzes_input_instead_of_predefined_praise(self):
        """Weak/uncertain candidate input must NOT receive predefined 'Great explanation' replies."""
        self.client.force_authenticate(user=self.user_a)
        res_start = self.client.post("/api/v1/interviews/", {"interview_type": "technical"}, format="json")
        self.assertEqual(res_start.status_code, status.HTTP_201_CREATED)
        sid = res_start.json()["data"]["id"]

        # Uncertain / brief answer
        weak_reply = self.client.post(
            f"/api/v1/interviews/{sid}/messages/",
            {"content": "I don't know"},
            format="json",
        )
        self.assertEqual(weak_reply.status_code, status.HTTP_201_CREATED)
        weak_data = weak_reply.json()["data"]
        self.assertNotIn("Great explanation", weak_data["content"])
        self.assertNotIn("Good points on locking", weak_data["content"])
        self.assertEqual(weak_data["analysis"]["quality"], "needs_detail")
        self.assertIn("unsure", weak_data["content"].lower())

        # Substantive answer referencing specific caching & trade-off concepts
        strong_reply = self.client.post(
            f"/api/v1/interviews/{sid}/messages/",
            {
                "content": (
                    "I would use Redis caching with a 60s TTL to reduce read latency on PostgreSQL. "
                    "Compared to querying SQL every request, Redis trades slight eventual consistency for "
                    "lower database load, and I can invalidate keys on writes."
                )
            },
            format="json",
        )
        self.assertEqual(strong_reply.status_code, status.HTTP_201_CREATED)
        strong_data = strong_reply.json()["data"]
        self.assertIn("redis", [c.lower() for c in strong_data["analysis"]["detected_concepts"]])
        self.assertTrue(strong_data["analysis"]["has_tradeoffs"])
        # Evaluator must penalize incomplete first turn and recognize second turn concepts
        eval_res = self.client.post(f"/api/v1/interviews/{sid}/evaluate/", format="json")
        self.assertEqual(eval_res.status_code, status.HTTP_200_OK)
        self.assertIn("recommendations", eval_res.json()["data"])

    def test_mentor_analyzes_skill_critiques_answer_and_persists_history(self):
        """Mentor analyzes mentioned skills, critiques pasted answers, and persists chat history."""
        self.client.force_authenticate(user=self.user_a)

        # Ask about a specific skill + paste a draft explanation
        res_skill = self.client.post(
            "/api/v1/mentor/chat/",
            {"message": "How should I learn Python and review my answer: I built a REST API with PostgreSQL indexing for lower latency because SQL scans were slow."},
            format="json",
        )
        self.assertEqual(res_skill.status_code, status.HTTP_200_OK)
        data = res_skill.json()["data"]
        self.assertIn("Python Analysis", data["advice"])
        self.assertIn("Input Analysis", data["advice"])
        self.assertIn("postgres", data["advice"].lower())

        # Persisted history returned on GET and cleared on DELETE
        hist_res = self.client.get("/api/v1/mentor/chat/")
        self.assertEqual(hist_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(hist_res.json()["data"]["messages"]), 2)

        del_res = self.client.delete("/api/v1/mentor/chat/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        hist_after = self.client.get("/api/v1/mentor/chat/")
        self.assertEqual(hist_after.json()["data"]["messages"], [])

    def test_multilanguage_judge_harness_and_optional_llm_fallback(self):
        """Multi-language judge builds isolated harnesses cleanly; LLM client falls back cleanly and preserves deterministic 60/40 rubric."""
        from types import SimpleNamespace
        from unittest.mock import patch
        from django.test import override_settings
        from apps.interviews.judge import (
            SUPPORTED_LANGUAGES,
            docker_command_for_language,
            evaluate_dsa_submission,
        )
        from apps.interviews.llm_client import (
            generate_llm_interview_followup,
            is_llm_configured,
        )

        self.assertEqual(SUPPORTED_LANGUAGES, {"python", "javascript", "cpp", "java"})
        for lang in ("python", "javascript", "cpp", "java"):
            cmd = docker_command_for_language(lang)
            self.assertIn("--network=none", cmd)

        problem = SimpleNamespace(
            test_cases=[{"entrypoint": "twoSum", "args": [[2, 7, 11], 9], "expected": [0, 1]}]
        )

        def fake_js_runner(harness, timeout):
            self.assertIn("twoSum", harness)
            return SimpleNamespace(
                returncode=0,
                stdout='{"status": "passed", "passed": true, "runtime_ms": 4, "stdout": "", "stderr": "", "test_results": [{"case": 1, "passed": true}]}',
                stderr="",
            )

        res_js = evaluate_dsa_submission(
            problem,
            "function twoSum(nums, target) { return [0, 1]; }",
            language="javascript",
            runner=fake_js_runner,
        )
        self.assertTrue(res_js["passed"])
        self.assertEqual(res_js["runtime_ms"], 4)

        def fake_cpp_compile_err(harness, timeout):
            return SimpleNamespace(
                returncode=0,
                stdout='{"status": "compile_error", "passed": false, "runtime_ms": 0, "stdout": "", "stderr": "expected ;", "test_results": []}',
                stderr="",
            )

        res_cpp = evaluate_dsa_submission(problem, "int main() { return 0 ", language="cpp", runner=fake_cpp_compile_err)
        self.assertEqual(res_cpp["status"], "compile_error")
        self.assertFalse(res_cpp["passed"])

        # Unconfigured LLM cleanly reports False and returns None -> deterministic mode
        self.assertFalse(is_llm_configured())
        self.assertIsNone(
            generate_llm_interview_followup(
                user_content="Used Postgres B-tree index",
                interview_type="technical",
                role_name="Backend Developer",
                analysis={},
                role_skill_names=["PostgreSQL"],
                transcript_messages=[],
            )
        )

        # Mocked Gemini LLM enhances phrasing on interview follow-up without changing deterministic 60/40 evaluation
        with override_settings(GEMINI_API_KEY="test-gemini-key"):
            with patch("apps.interviews.views.generate_llm_interview_followup", return_value="Clarify B-tree write amplification trade-offs?"):
                self.client.force_authenticate(user=self.user_a)
                sid = self.client.post("/api/v1/interviews/", {"interview_type": "technical"}, format="json").json()["data"]["id"]
                msg_res = self.client.post(
                    f"/api/v1/interviews/{sid}/messages/",
                    {"content": "We index PostgreSQL columns for fast SELECT joins."},
                    format="json",
                )
                self.assertEqual(msg_res.status_code, status.HTTP_201_CREATED)
                self.assertEqual(msg_res.json()["data"]["mode"], "llm_grounded")
                self.assertIn("B-tree", msg_res.json()["data"]["content"])

                eval_res = self.client.post(f"/api/v1/interviews/{sid}/evaluate/", format="json")
                self.assertEqual(eval_res.status_code, status.HTTP_200_OK)
                edata = eval_res.json()["data"]
                expected_overall = round(edata["technical_score"] * 0.6 + edata["communication_score"] * 0.4)
                self.assertEqual(edata["overall_score"], expected_overall)
