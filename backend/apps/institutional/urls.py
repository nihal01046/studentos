from django.urls import path
from apps.institutional.views import (
    AdminSystemMetricsView,
    CollegeCohortAnalyticsView,
    CollegePlacementDriveApplyView,
    CollegePlacementDriveListView,
)

urlpatterns = [
    # College & TPO Portal
    path("college/cohort/", CollegeCohortAnalyticsView.as_view(), name="college-cohort-analytics"),
    path("college/drives/", CollegePlacementDriveListView.as_view(), name="college-drives-list"),
    path("college/drives/<uuid:pk>/apply/", CollegePlacementDriveApplyView.as_view(), name="college-drive-apply"),
    # Admin System Metrics
    path("admin/metrics/", AdminSystemMetricsView.as_view(), name="admin-system-metrics"),
]
