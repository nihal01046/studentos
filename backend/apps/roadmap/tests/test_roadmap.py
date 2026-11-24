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
