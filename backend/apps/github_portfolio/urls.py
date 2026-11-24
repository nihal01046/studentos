from django.urls import path
from apps.github_portfolio.views import (
    GitHubProfileView,
    GitHubRecommendationsView,
    GitHubRepositoryDetailView,
    GitHubRepositoryListView,
    GitHubSyncView,
)

urlpatterns = [
    path("profile/", GitHubProfileView.as_view(), name="github-profile"),
    path("sync/", GitHubSyncView.as_view(), name="github-sync"),
    path("repositories/", GitHubRepositoryListView.as_view(), name="github-repositories-list"),
    path("repositories/<uuid:pk>/", GitHubRepositoryDetailView.as_view(), name="github-repository-detail"),
    path("recommendations/", GitHubRecommendationsView.as_view(), name="github-recommendations"),
]
