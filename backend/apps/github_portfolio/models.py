import uuid
from django.db import models
from django.utils import timezone
from apps.students.models import StudentProfile

from .social_models import ConsentRecord, LinkedProfile  # noqa: F401


class GitHubProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="github_profile",
    )
    username = models.CharField(max_length=120)
    profile_url = models.URLField(max_length=300)
    avatar_url = models.URLField(max_length=300, blank=True, default="")
    public_repos_count = models.PositiveIntegerField(default=0)
    total_stars_count = models.PositiveIntegerField(default=0)
    top_languages = models.JSONField(default=list)
    overall_relevance_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
    )
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "github_profiles"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["student"]),
            models.Index(fields=["username"]),
        ]

    def __str__(self):
        return f"GitHub Profile for {self.username} (Score: {self.overall_relevance_score})"


class GitHubRepository(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    github_profile = models.ForeignKey(
        GitHubProfile,
        on_delete=models.CASCADE,
        related_name="repositories",
    )
    name = models.CharField(max_length=200)
    full_name = models.CharField(max_length=255)
    html_url = models.URLField(max_length=300)
    description = models.TextField(blank=True, default="")
    language = models.CharField(max_length=100, blank=True, default="")
    stars_count = models.PositiveIntegerField(default=0)
    forks_count = models.PositiveIntegerField(default=0)
    has_readme = models.BooleanField(default=False)
    has_tests = models.BooleanField(default=False)
    commit_count = models.PositiveIntegerField(default=0)
    topics = models.JSONField(default=list)
    role_relevance_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
    )
    score_breakdown = models.JSONField(default=dict)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "github_repositories"
        ordering = ["-role_relevance_score", "-stars_count"]
        indexes = [
            models.Index(fields=["github_profile", "is_featured"]),
            models.Index(fields=["role_relevance_score"]),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.role_relevance_score}%)"
