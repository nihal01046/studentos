"""
Roadmap & Daily Execution Tests
Verifies determinism, daily study sizing, 3 prioritized actions, and task events.
"""

from datetime import date
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.careers.models import CareerGoal, JobRole, JobRoleSkill, Skill, StudentSkill
from apps.roadmap.generator import generate_roadmap_for_profile, get_daily_actions, handle_task_event
from apps.roadmap.models import Roadmap, RoadmapMilestone, RoadmapTask, TaskEvent
from apps.roadmap.study_notes import (
    STUDY_NOTE_CATEGORIES,
    STUDY_NOTES_DATA,
    get_study_notes_for_skill,
    list_study_notes,
)
from apps.students.models import StudentProfile

User = get_user_model()


class RoadmapTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

        # User A
        self.user_a = User.objects.create_user(
            email="roadmap_student_a@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_a = self.user_a.profile
        self.profile_a.daily_study_minutes = 90
        self.profile_a.course = "btech"
        self.profile_a.save()

        # User B
        self.user_b = User.objects.create_user(
            email="roadmap_student_b@example.com",
            password="StrongPassword123!",
            is_active=True,
            is_email_verified=True,
        )
        self.profile_b = self.user_b.profile
        self.profile_b.save()

        # Skills & Role
        self.skill_py = Skill.objects.create(name="Python", slug="python", category="language")
        self.skill_dj = Skill.objects.create(name="Django", slug="django", category="framework")
        self.skill_sql = Skill.objects.create(name="PostgreSQL", slug="postgresql", category="database")

        self.role = JobRole.objects.create(
            slug="backend-developer",
            title="Backend Developer",
            family="backend",
            is_active=True,
        )
        JobRoleSkill.objects.create(role=self.role, skill=self.skill_py, required_level=80, weight=2.0)
        JobRoleSkill.objects.create(role=self.role, skill=self.skill_dj, required_level=75, weight=2.0)
        JobRoleSkill.objects.create(role=self.role, skill=self.skill_sql, required_level=70, weight=1.5)

        # Student A Goal
        CareerGoal.objects.create(profile=self.profile_a, role=self.role, is_primary=True)

    def test_roadmap_determinism(self):
        """Identical inputs must generate the exact same roadmap structure and milestone order."""
        r1 = generate_roadmap_for_profile(self.profile_a, force_regenerate=True)
        milestones_1 = list(r1.milestones.values_list("title", "order"))

        r2 = generate_roadmap_for_profile(self.profile_a, force_regenerate=True)
        milestones_2 = list(r2.milestones.values_list("title", "order"))

        self.assertEqual(milestones_1, milestones_2)
        self.assertGreater(len(milestones_1), 0)

    def test_task_load_never_exceeds_daily_study_time(self):
        """Every generated task must be sized to <= student's daily_study_minutes."""
        roadmap = generate_roadmap_for_profile(self.profile_a, force_regenerate=True)
        tasks = RoadmapTask.objects.filter(milestone__roadmap=roadmap)
        self.assertTrue(tasks.exists())
        for t in tasks:
            self.assertLessEqual(
                t.estimated_minutes,
                self.profile_a.daily_study_minutes,
                f"Task {t.title} duration {t.estimated_minutes} exceeds study minutes {self.profile_a.daily_study_minutes}",
            )

    def test_what_should_i_do_now_engine(self):
        """Engine returns exactly 3 actions with priority rank and explanations."""
        generate_roadmap_for_profile(self.profile_a)
        res = get_daily_actions(self.profile_a)

        self.assertEqual(res["total_actions"], 3)
        self.assertEqual(len(res["actions"]), 3)
        for act in res["actions"]:
            self.assertIn("priority_rank", act)
            self.assertIn("reason", act)
            self.assertIn(str(self.profile_a.daily_study_minutes), act["reason"])

    def test_task_events_lifecycle(self):
        """Start, complete, skip, and reschedule events update task and student skill level."""
        roadmap = generate_roadmap_for_profile(self.profile_a)
        task = RoadmapTask.objects.filter(milestone__roadmap=roadmap).first()

        # 1. Start task
        res_start = handle_task_event(str(task.id), self.profile_a, "start")
        self.assertEqual(res_start["status"], "in_progress")
        task.refresh_from_db()
        self.assertEqual(task.status, "in_progress")

        # 2. Complete task -> updates StudentSkill competency level
        res_comp = handle_task_event(str(task.id), self.profile_a, "complete")
        self.assertEqual(res_comp["status"], "completed")
        task.refresh_from_db()
        self.assertEqual(task.status, "completed")
        self.assertIsNotNone(task.completed_at)

        # Assert student skill was updated
        std_skill = StudentSkill.objects.filter(profile=self.profile_a, skill=task.milestone.skill).first()
        self.assertIsNotNone(std_skill)
        self.assertGreaterEqual(std_skill.level, 25)

        # 3. Skip next task
        next_task = RoadmapTask.objects.filter(milestone__roadmap=roadmap, status="pending").first()
        res_skip = handle_task_event(str(next_task.id), self.profile_a, "skip")
        self.assertEqual(res_skip["status"], "skipped")
        next_task.refresh_from_db()
        self.assertEqual(next_task.status, "skipped")

    def test_cross_user_isolation(self):
        """User B cannot mutate User A's roadmap task (returns 404)."""
        roadmap_a = generate_roadmap_for_profile(self.profile_a)
        task_a = RoadmapTask.objects.filter(milestone__roadmap=roadmap_a).first()

        self.client.force_authenticate(user=self.user_b)
        url = f"/api/v1/roadmap/tasks/{task_a.id}/event/"
        res = self.client.post(url, {"event_type": "complete"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_curated_study_notes_coverage_and_no_videos(self):
        """All 61 catalog skills have structured written study notes and zero video references."""
        self.assertEqual(len(STUDY_NOTES_DATA), 61)
        seen_slugs = set()
        for entry in STUDY_NOTES_DATA:
            seen_slugs.add(entry["slug"])
            self.assertIn(entry["category"], STUDY_NOTE_CATEGORIES)
            self.assertTrue(entry["overview"])
            self.assertTrue(entry["roadmap"]["beginner"])
            self.assertTrue(entry["roadmap"]["intermediate"])
            self.assertTrue(entry["roadmap"]["advanced"])
            self.assertTrue(entry["key_notes"])
            self.assertTrue(entry["practice_project"])
            self.assertGreaterEqual(len(entry["interview_questions"]), 1)
            serialized = str(entry).lower()
            self.assertNotIn("youtube", serialized)
            self.assertNotIn("youtu.be", serialized)
        self.assertEqual(len(seen_slugs), 61)

    def test_roadmap_api_includes_study_notes_without_time_estimates(self):
        """GET /api/v1/roadmap/ and /roadmap/notes/ expose study notes without skill time estimates."""
        # Unauthenticated rejected
        unauth_res = self.client.get("/api/v1/roadmap/notes/")
        self.assertEqual(unauth_res.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.user_a)
        res = self.client.get("/api/v1/roadmap/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        payload = res.data
        self.assertNotIn("total_remaining_hours", payload)
        self.assertNotIn("total_estimated_days", payload)
        self.assertGreater(len(payload["milestones"]), 0)

        first = payload["milestones"][0]
        self.assertEqual(first["skill_slug"], "python")
        self.assertNotIn("estimated_hours", first)
        self.assertNotIn("remaining_hours", first)
        self.assertNotIn("estimated_days", first)
        self.assertNotIn("time_breakdown", first)
        self.assertIsNotNone(first["study_notes"])
        self.assertEqual(first["study_notes"]["slug"], "python")
        self.assertTrue(first["tasks"][0]["title"].startswith("Read Beginner Study Notes"))

        # Notes catalog filter + single note detail
        notes_res = self.client.get("/api/v1/roadmap/notes/?category=Languages&q=python")
        self.assertEqual(notes_res.status_code, status.HTTP_200_OK)
        self.assertEqual(notes_res.data["total"], 1)
        self.assertEqual(notes_res.data["notes"][0]["slug"], "python")

        detail_res = self.client.get("/api/v1/roadmap/notes/python/")
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data["student_progress"]["required_level"], 80)
        self.assertNotIn("estimated_hours", detail_res.data["student_progress"])
        self.assertNotIn("estimated_days", detail_res.data["student_progress"])

        not_found_res = self.client.get("/api/v1/roadmap/notes/unknown-skill-xyz/")
        self.assertEqual(not_found_res.status_code, status.HTTP_404_NOT_FOUND)

    def test_milestone_direct_completion_reopen_and_isolation(self):
        """Milestones & Study Notes stages track progress, complete skills, reopen cleanly, and isolate users."""
        roadmap = generate_roadmap_for_profile(self.profile_a)
        milestone = roadmap.milestones.order_by("order").first()

        # Cross-user 404 isolation
        self.client.force_authenticate(user=self.user_b)
        cross_res = self.client.post(
            f"/api/v1/roadmap/milestones/{milestone.id}/event/",
            {"action": "complete"},
            format="json",
        )
        self.assertEqual(cross_res.status_code, status.HTTP_404_NOT_FOUND)

        # Authenticated user checks serialized stages & completes 1 stage
        self.client.force_authenticate(user=self.user_a)
        rm_res = self.client.get("/api/v1/roadmap/")
        self.assertEqual(rm_res.status_code, status.HTTP_200_OK)
        m_data = rm_res.data["milestones"][0]
        self.assertEqual(m_data["total_stages"], 4)
        self.assertEqual(m_data["completed_stages"], 0)
        self.assertEqual(m_data["progress_percent"], 0)
        self.assertEqual(
            [s["stage_key"] for s in m_data["stages"]],
            ["beginner", "intermediate", "advanced", "practice_project"],
        )

        # Complete Beginner stage
        first_stage_id = m_data["stages"][0]["task_id"]
        stage_res = self.client.post(
            f"/api/v1/roadmap/tasks/{first_stage_id}/event/",
            {"event_type": "complete"},
            format="json",
        )
        self.assertEqual(stage_res.status_code, status.HTTP_200_OK)
        self.assertEqual(stage_res.data["status"], "completed")

        # Mark entire milestone completed -> all 4 tasks become completed and StudentSkill meets target in Skills & Gaps
        complete_ms_res = self.client.post(
            f"/api/v1/roadmap/milestones/{milestone.id}/event/",
            {"action": "complete"},
            format="json",
        )
        self.assertEqual(complete_ms_res.status_code, status.HTTP_200_OK)
        self.assertEqual(complete_ms_res.data["status"], "completed")

        std_skill = StudentSkill.objects.get(profile=self.profile_a, skill=milestone.skill)
        level_after_complete = std_skill.level
        self.assertEqual(level_after_complete, 89)  # 89 * 0.90 = 80.1 >= target_level 80

        gaps_res = self.client.get("/api/v1/careers/gaps/")
        self.assertEqual(gaps_res.status_code, status.HTTP_200_OK)
        py_gap = next(g for g in gaps_res.data["gaps"] if g["slug"] == "python")
        self.assertEqual(py_gap["gap_points"], 0.0)
        self.assertEqual(py_gap["priority"], "none")
        self.assertEqual(py_gap["status"], "strong")

        # Reopen milestone -> status becomes pending, StudentSkill reverts cleanly, and re-completing restores 89
        reopen_res = self.client.post(
            f"/api/v1/roadmap/milestones/{milestone.id}/event/",
            {"action": "reopen"},
            format="json",
        )
        self.assertEqual(reopen_res.status_code, status.HTTP_200_OK)
        self.assertEqual(reopen_res.data["status"], "pending")
        std_skill.refresh_from_db()
        self.assertEqual(std_skill.level, 0)

        recomplete_res = self.client.post(
            f"/api/v1/roadmap/milestones/{milestone.id}/event/",
            {"action": "complete"},
            format="json",
        )
        self.assertEqual(recomplete_res.status_code, status.HTTP_200_OK)
        std_skill.refresh_from_db()
        self.assertEqual(std_skill.level, level_after_complete)
