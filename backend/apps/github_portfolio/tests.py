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

        # Unfeature
        res_un = self.client.patch(f"/api/v1/github/repositories/{repo.id}/", {"is_featured": False}, format="json")
        self.assertEqual(res_un.status_code, status.HTTP_200_OK)
        self.assertFalse(res_un.json()["data"]["is_featured"])
        repo.refresh_from_db()
        self.assertFalse(repo.is_featured)

    def test_sync_invalid_username_rejected_without_fake_repos(self):
        res = self.client.post("/api/v1/github/sync/", {"username": "invalid username!!"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertEqual(GitHubRepository.objects.count(), 0)

    def test_sync_live_github_api_scenarios(self):
        from unittest.mock import patch
        from apps.github_portfolio.client import (
            GitHubRateLimitError,
            GitHubUnavailableError,
            GitHubUserNotFoundError,
        )

        # 1. Valid GitHub username + repeated sync
        mock_payload = {
            "username": "real-student-gh",
            "profile_url": "https://github.com/real-student-gh",
            "avatar_url": "https://avatars.githubusercontent.com/u/1?v=4",
            "repositories": [
                {
                    "name": "campus-tracker",
                    "full_name": "real-student-gh/campus-tracker",
                    "html_url": "https://github.com/real-student-gh/campus-tracker",
                    "description": "Student assignment tracker built with Python and Django.",
                    "language": "Python",
                    "stars_count": 3,
                    "forks_count": 1,
                    "has_readme": True,
                    "has_tests": True,
                    "commit_count": 12,
                    "topics": ["python", "django"],
                    "is_featured": False,
                }
            ],
        }
        with patch("apps.github_portfolio.views.fetch_github_user_portfolio", return_value=mock_payload):
            res1 = self.client.post("/api/v1/github/sync/", {"username": "real-student-gh"}, format="json")
            self.assertEqual(res1.status_code, status.HTTP_200_OK)
            repos1 = res1.json()["data"]["repositories"]
            self.assertEqual(len(repos1), 1)
            self.assertEqual(repos1[0]["name"], "campus-tracker")

            # Feature repo, then repeat sync and ensure featured flag survives repeated sync cleanly
            repo_id = repos1[0]["id"]
            self.client.patch(f"/api/v1/github/repositories/{repo_id}/", {"is_featured": True}, format="json")

            res2 = self.client.post("/api/v1/github/sync/", {"username": "real-student-gh"}, format="json")
            self.assertEqual(res2.status_code, status.HTTP_200_OK)
            self.assertEqual(len(res2.json()["data"]["repositories"]), 1)
            self.assertTrue(res2.json()["data"]["repositories"][0]["is_featured"])

        # 2. Valid GitHub user with zero public repositories
        empty_payload = {
            "username": "quiet-student",
            "profile_url": "https://github.com/quiet-student",
            "avatar_url": "",
            "repositories": [],
        }
        with patch("apps.github_portfolio.views.fetch_github_user_portfolio", return_value=empty_payload):
            res_empty = self.client.post("/api/v1/github/sync/", {"username": "quiet-student"}, format="json")
            self.assertEqual(res_empty.status_code, status.HTTP_200_OK)
            self.assertEqual(res_empty.json()["data"]["repositories"], [])
            self.assertEqual(float(res_empty.json()["data"]["overall_relevance_score"]), 0.0)

        # 3. GitHub user not found -> 404 NOT_FOUND
        with patch(
            "apps.github_portfolio.views.fetch_github_user_portfolio",
            side_effect=GitHubUserNotFoundError("GitHub user 'ghost' was not found."),
        ):
            res_nf = self.client.post("/api/v1/github/sync/", {"username": "ghost-user-999"}, format="json")
            self.assertEqual(res_nf.status_code, status.HTTP_404_NOT_FOUND)

        # 4. Rate limit -> 429 RATE_LIMITED
        with patch(
            "apps.github_portfolio.views.fetch_github_user_portfolio",
            side_effect=GitHubRateLimitError("Rate limit exceeded."),
        ):
            res_rl = self.client.post("/api/v1/github/sync/", {"username": "octocat"}, format="json")
            self.assertEqual(res_rl.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

        # 5. API failure -> 503 SERVICE_UNAVAILABLE (no fake repos created)
        with patch(
            "apps.github_portfolio.views.fetch_github_user_portfolio",
            side_effect=GitHubUnavailableError("GitHub unreachable."),
        ):
            res_down = self.client.post("/api/v1/github/sync/", {"username": "octocat"}, format="json")
            self.assertEqual(res_down.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
            self.assertEqual(res_down.json()["error"]["code"], "SERVICE_UNAVAILABLE")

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

    def test_disconnect_github_profile_clears_portfolio(self):
        gh = GitHubProfile.objects.create(
            student=self.profile,
            username="devuser",
            profile_url="https://github.com/devuser",
            public_repos_count=1,
        )
        GitHubRepository.objects.create(
            github_profile=gh,
            name="demo-repo",
            full_name="devuser/demo-repo",
            html_url="https://github.com/devuser/demo-repo",
        )
        res = self.client.delete("/api/v1/github/profile/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.json()["data"]["disconnected"])
        get_res = self.client.get("/api/v1/github/profile/")
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertFalse(get_res.json()["data"]["connected"])

    def test_get_project_recommendations(self):
        res = self.client.get("/api/v1/github/recommendations/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertIn("recommendations", data)
        self.assertGreaterEqual(len(data["recommendations"]), 1)
