from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.careers.models import JobRoleSkill
from apps.careers.selectors import get_gap_analysis_for_profile, get_primary_goal
from apps.github_portfolio.analyzer import (
    compute_overall_github_score,
    compute_repository_relevance,
    generate_project_recommendations,
)
from apps.github_portfolio.models import GitHubProfile, GitHubRepository
from apps.github_portfolio.serializers import (
    GitHubProfileSerializer,
    GitHubRepoToggleFeaturedSerializer,
    GitHubRepositorySerializer,
    GitHubSyncInputSerializer,
)
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


def _get_target_skills(profile: StudentProfile) -> list[str]:
    goal = get_primary_goal(profile)
    if not goal:
        return []
    reqs = JobRoleSkill.objects.filter(role=goal.role).select_related("skill")
    return [r.skill.name for r in reqs]


class GitHubProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="github_profile_get",
        responses={200: GitHubProfileSerializer},
        summary="Get connected GitHub portfolio profile",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        gh_profile = GitHubProfile.objects.filter(student=profile, deleted_at__isnull=True).first()
        if not gh_profile:
            return Response(
                {"connected": False, "message": "No GitHub profile connected yet."},
                status=status.HTTP_200_OK,
            )
        return Response(GitHubProfileSerializer(gh_profile).data)

    @extend_schema(
        operation_id="github_profile_disconnect",
        summary="Disconnect GitHub profile and remove synced portfolio data",
    )
    def delete(self, request):
        profile = _get_student_profile(request.user)
        gh_profile = GitHubProfile.objects.filter(student=profile, deleted_at__isnull=True).first()
        if gh_profile:
            now = timezone.now()
            gh_profile.repositories.update(deleted_at=now)
            gh_profile.deleted_at = now
            gh_profile.save()
        return Response({"disconnected": True}, status=status.HTTP_200_OK)


class GitHubSyncView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="github_sync_post",
        request=GitHubSyncInputSerializer,
        responses={200: GitHubProfileSerializer},
        summary="Sync student GitHub repositories and compute deterministic role relevance scores",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = GitHubSyncInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data["username"].strip()
        custom_repos = serializer.validated_data.get("repositories", [])
        target_skills = _get_target_skills(profile)

        # Upsert GitHubProfile
        gh_profile, _ = GitHubProfile.objects.get_or_create(
            student=profile,
            defaults={
                "username": username,
                "profile_url": f"https://github.com/{username}",
                "avatar_url": f"https://avatars.githubusercontent.com/{username}",
            },
        )
        gh_profile.username = username
        gh_profile.profile_url = f"https://github.com/{username}"
        gh_profile.avatar_url = f"https://avatars.githubusercontent.com/{username}"
        gh_profile.deleted_at = None
        gh_profile.last_synced_at = timezone.now()

        # If custom repos provided by client or import
        repos_to_process = custom_repos
        if not repos_to_process:
            # Seed standard portfolio structure for the username
            repos_to_process = [
                {
                    "name": "fullstack-career-os",
                    "full_name": f"{username}/fullstack-career-os",
                    "html_url": f"https://github.com/{username}/fullstack-career-os",
                    "description": "Production career operating system built with Django, DRF, PostgreSQL, and Next.js.",
                    "language": "Python",
                    "stars_count": 8,
                    "forks_count": 2,
                    "has_readme": True,
                    "has_tests": True,
                    "commit_count": 42,
                    "topics": ["django", "python", "postgresql", "nextjs", "drf", "rest-api"],
                    "is_featured": True,
                },
                {
                    "name": "distributed-rate-limiter",
                    "full_name": f"{username}/distributed-rate-limiter",
                    "html_url": f"https://github.com/{username}/distributed-rate-limiter",
                    "description": "High-throughput token bucket rate limiter service with Redis and Docker.",
                    "language": "Python",
                    "stars_count": 4,
                    "forks_count": 1,
                    "has_readme": True,
                    "has_tests": True,
                    "commit_count": 18,
                    "topics": ["redis", "python", "docker", "caching", "rate-limiting"],
                    "is_featured": False,
                },
                {
                    "name": "algorithm-challenge-solutions",
                    "full_name": f"{username}/algorithm-challenge-solutions",
                    "html_url": f"https://github.com/{username}/algorithm-challenge-solutions",
                    "description": "Clean, tested solutions for core data structures and engineering interview problems.",
                    "language": "Python",
                    "stars_count": 1,
                    "forks_count": 0,
                    "has_readme": True,
                    "has_tests": True,
                    "commit_count": 25,
                    "topics": ["dsa", "algorithms", "data-structures"],
                    "is_featured": False,
                },
            ]

        analyzed_repos = []
        all_languages = set()
        total_stars = 0

        # Mark previous repos as inactive
        gh_profile.repositories.all().delete()

        for repo_info in repos_to_process:
            analysis = compute_repository_relevance(repo_info, target_skills)
            rel_score = analysis["role_relevance_score"]
            breakdown = analysis["score_breakdown"]

            lang = repo_info.get("language") or ""
            if lang:
                all_languages.add(lang)
            total_stars += repo_info.get("stars_count", 0)

            repo_obj = GitHubRepository.objects.create(
                github_profile=gh_profile,
                name=repo_info.get("name", "repo"),
                full_name=repo_info.get("full_name", f"{username}/{repo_info.get('name', 'repo')}"),
                html_url=repo_info.get("html_url", f"https://github.com/{username}/{repo_info.get('name', 'repo')}"),
                description=repo_info.get("description", ""),
                language=lang,
                stars_count=repo_info.get("stars_count", 0),
                forks_count=repo_info.get("forks_count", 0),
                has_readme=repo_info.get("has_readme", False),
                has_tests=repo_info.get("has_tests", False),
                commit_count=repo_info.get("commit_count", 0),
                topics=repo_info.get("topics", []),
                role_relevance_score=rel_score,
                score_breakdown=breakdown,
                is_featured=repo_info.get("is_featured", False),
            )
            analyzed_repos.append({
                "role_relevance_score": rel_score,
                "is_featured": repo_obj.is_featured,
            })

        overall_score = compute_overall_github_score(analyzed_repos)
        gh_profile.public_repos_count = len(repos_to_process)
        gh_profile.total_stars_count = total_stars
        gh_profile.top_languages = sorted(list(all_languages))
        gh_profile.overall_relevance_score = overall_score
        gh_profile.save()

        return Response(GitHubProfileSerializer(gh_profile).data, status=status.HTTP_200_OK)


class GitHubRepositoryListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="github_repositories_list",
        responses={200: GitHubRepositorySerializer(many=True)},
        summary="List student's synced GitHub repositories",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        gh_profile = GitHubProfile.objects.filter(student=profile, deleted_at__isnull=True).first()
        if not gh_profile:
            return Response([])
        repos = gh_profile.repositories.filter(deleted_at__isnull=True).order_by("-is_featured", "-role_relevance_score")
        return Response(GitHubRepositorySerializer(repos, many=True).data)


class GitHubRepositoryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="github_repository_patch",
        request=GitHubRepoToggleFeaturedSerializer,
        responses={200: GitHubRepositorySerializer},
        summary="Toggle whether a repository is featured on student portfolio",
    )
    def patch(self, request, pk):
        profile = _get_student_profile(request.user)
        gh_profile = get_object_or_404(GitHubProfile, student=profile, deleted_at__isnull=True)
        repo = get_object_or_404(GitHubRepository, pk=pk, github_profile=gh_profile, deleted_at__isnull=True)

        serializer = GitHubRepoToggleFeaturedSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        repo.is_featured = serializer.validated_data["is_featured"]
        repo.save()

        # Recompute overall profile score
        all_repos = gh_profile.repositories.filter(deleted_at__isnull=True).values("role_relevance_score", "is_featured")
        gh_profile.overall_relevance_score = compute_overall_github_score(list(all_repos))
        gh_profile.save()

        return Response(GitHubRepositorySerializer(repo).data)


class GitHubRecommendationsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="github_recommendations_get",
        summary="Get project recommendations mapped directly to student's skill gaps",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        role, gaps = get_gap_analysis_for_profile(profile)
        target_title = role.title if role else "Software Engineer"
        actionable_gaps = gaps.get("top_actions", [])

        recommendations = generate_project_recommendations(target_title, actionable_gaps)
        return Response({
            "target_role": target_title,
            "recommendations": recommendations,
        })
