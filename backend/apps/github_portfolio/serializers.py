from rest_framework import serializers
from apps.github_portfolio.models import GitHubProfile, GitHubRepository


class GitHubRepositorySerializer(serializers.ModelSerializer):
    class Meta:
        model = GitHubRepository
        fields = [
            "id",
            "name",
            "full_name",
            "html_url",
            "description",
            "language",
            "stars_count",
            "forks_count",
            "has_readme",
            "has_tests",
            "commit_count",
            "topics",
            "role_relevance_score",
            "score_breakdown",
            "is_featured",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "role_relevance_score",
            "score_breakdown",
            "created_at",
        ]


class GitHubProfileSerializer(serializers.ModelSerializer):
    repositories = GitHubRepositorySerializer(many=True, read_only=True)

    class Meta:
        model = GitHubProfile
        fields = [
            "id",
            "username",
            "profile_url",
            "avatar_url",
            "public_repos_count",
            "total_stars_count",
            "top_languages",
            "overall_relevance_score",
            "last_synced_at",
            "repositories",
        ]
        read_only_fields = fields


class GitHubSyncInputSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=120, required=True)
    # Optional list of custom repositories for verification or direct student import
    repositories = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
    )


class GitHubRepoToggleFeaturedSerializer(serializers.Serializer):
    is_featured = serializers.BooleanField(required=True)
