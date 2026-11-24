import uuid
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.github_portfolio.analyzer import (
    compute_overall_github_score,
    compute_repository_relevance,
    generate_project_recommendations,
)
from apps.github_portfolio.models import GitHubProfile, GitHubRepository
from apps.students.models import StudentProfile


class GitHubAnalyzerUnitTests(TestCase):
    def test_compute_repository_relevance_clean(self):
        repo_data = {
            "name": "ecommerce-api",
            "description": "High-performance REST API built with Django and PostgreSQL",
            "language": "Python",
            "has_readme": True,
            "has_tests": True,
            "commit_count": 35,
            "stars_count": 12,
            "forks_count": 3,
            "topics": ["django", "postgresql", "rest-api", "docker"],
        }
        target_skills = ["Python", "Django", "PostgreSQL"]
        result = compute_repository_relevance(repo_data, target_skills)

        score = result["role_relevance_score"]
        self.assertGreaterEqual(score, 75.0)
        self.assertLessEqual(score, 100.0)

        breakdown = result["score_breakdown"]
        self.assertEqual(breakdown["readme_score"], 25)
        self.assertEqual(breakdown["skill_alignment_score"], 40)
        self.assertGreaterEqual(breakdown["engineering_rigour_score"], 25)
        self.assertIn("python", breakdown["matched_skills"])
        self.assertIn("django", breakdown["matched_skills"])

    def test_compute_repository_relevance_minimal(self):
        repo_data = {
            "name": "scratch-notes",
            "description": "",
            "language": "",
            "has_readme": False,
            "has_tests": False,
            "commit_count": 1,
            "stars_count": 0,
            "forks_count": 0,
            "topics": [],
        }
        result = compute_repository_relevance(repo_data, ["Python"])
        self.assertEqual(result["role_relevance_score"], 0.0)

    def test_compute_overall_github_score_weighted(self):
        repos = [
            {"role_relevance_score": 90.0, "is_featured": True},   # weight 2 -> 180
            {"role_relevance_score": 60.0, "is_featured": False},  # weight 1 -> 60
        ]
        # (180 + 60) / 3 = 80.0
        overall = compute_overall_github_score(repos)
        self.assertEqual(overall, 80.0)

    def test_generate_project_recommendations_grounded(self):
        gaps = [
            {"skill_name": "PostgreSQL", "skill_slug": "postgresql", "reason": "Required for backend data persistence"},
            {"skill_name": "Docker", "skill_slug": "docker", "reason": "Needed for containerized deployments"},
        ]
        recs = generate_project_recommendations("Backend Engineer", gaps)
        self.assertEqual(len(recs), 2)
        self.assertIn("PostgreSQL", recs[0]["target_gap"])
        self.assertIn("Docker", recs[1]["target_gap"])


class GitHubPortfolioAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="portfolio_tester@example.com",
            password="StrongPassword123!",
            first_name="Portfolio",
            last_name="Student",
        )
        self.profile, _ = StudentProfile.objects.get_or_create(user=self.user)
        self.profile.course = "btech"
        self.profile.current_year = 3
        self.profile.save()
        self.client.force_authenticate(user=self.user)

        # Other user for cross-user tests
        self.other_user = User.objects.create_user(
            email="other_student@example.com",
            password="StrongPassword123!",
            first_name="Other",
            last_name="Student",
        )
        self.other_profile, _ = StudentProfile.objects.get_or_create(user=self.other_user)
        self.other_profile.course = "bca"
        self.other_profile.current_year = 2
        self.other_profile.save()

    def test_get_profile_unconnected(self):
        res = self.client.get("/api/v1/github/profile/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.json()["data"]["connected"])

    def test_sync_repositories_and_fetch(self):
        payload = {
            "username": "octocat-engineer",
            "repositories": [
                {
                    "name": "cloud-task-runner",
                    "full_name": "octocat-engineer/cloud-task-runner",
                    "html_url": "https://github.com/octocat-engineer/cloud-task-runner",
                    "description": "Distributed async task scheduler with Python and Redis.",
                    "language": "Python",
                    "stars_count": 5,
                    "forks_count": 1,
                    "has_readme": True,
                    "has_tests": True,
                    "commit_count": 20,
                    "topics": ["python", "redis", "asyncio"],
                    "is_featured": True,
                }
            ],
        }
        res = self.client.post("/api/v1/github/sync/", payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertEqual(data["username"], "octocat-engineer")
        self.assertEqual(len(data["repositories"]), 1)
        self.assertGreater(float(data["overall_relevance_score"]), 50.0)

        # Verify in database
        self.assertTrue(GitHubProfile.objects.filter(student=self.profile).exists())
        self.assertEqual(GitHubRepository.objects.filter(github_profile__student=self.profile).count(), 1)

    def test_toggle_featured_repository(self):
        gh_profile = GitHubProfile.objects.create(
            student=self.profile,
            username="devstudent",
            profile_url="https://github.com/devstudent",
        )
        repo = GitHubRepository.objects.create(
            github_profile=gh_profile,
            name="microservice-starter",
            full_name="devstudent/microservice-starter",
            html_url="https://github.com/devstudent/microservice-starter",
            role_relevance_score=85.0,
            is_featured=False,
        )

        res = self.client.patch(f"/api/v1/github/repositories/{repo.id}/", {"is_featured": True}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.json()["data"]["is_featured"])

        repo.refresh_from_db()
        self.assertTrue(repo.is_featured)

    def test_cross_user_isolation(self):
        other_gh = GitHubProfile.objects.create(
            student=self.other_profile,
            username="otherdev",
            profile_url="https://github.com/otherdev",
        )
        other_repo = GitHubRepository.objects.create(
            github_profile=other_gh,
            name="secret-repo",
            full_name="otherdev/secret-repo",
            html_url="https://github.com/otherdev/secret-repo",
        )

        # Authenticated as self.user, try to patch other_repo -> 404
        res = self.client.patch(f"/api/v1/github/repositories/{other_repo.id}/", {"is_featured": True}, format="json")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_project_recommendations(self):
        res = self.client.get("/api/v1/github/recommendations/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertIn("recommendations", data)
        self.assertGreaterEqual(len(data["recommendations"]), 1)
