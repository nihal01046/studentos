from django.urls import path
from apps.jobs.views import (
    JobApplicationDetailView,
    JobApplicationListView,
    JobFunnelStatsView,
    VerifiedJobDetailView,
    VerifiedJobListView,
)

urlpatterns = [
    path("jobs/", VerifiedJobListView.as_view(), name="jobs-list"),
    path("jobs/<uuid:pk>/", VerifiedJobDetailView.as_view(), name="jobs-detail"),
    path("jobs/applications/", JobApplicationListView.as_view(), name="jobs-applications-list"),
    path("jobs/applications/<uuid:pk>/", JobApplicationDetailView.as_view(), name="jobs-application-detail"),
    path("jobs/applications/funnel/", JobFunnelStatsView.as_view(), name="jobs-funnel-stats"),
]
