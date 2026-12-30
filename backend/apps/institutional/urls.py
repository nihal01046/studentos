from django.urls import path
from apps.institutional.views import (
    AdminSystemMetricsView,
    AdminTPOProvisionView,
    CollegeCohortAnalyticsView,
    CollegeDriveApplicationDetailView,
    CollegeDriveApplicationListView,
    CollegePlacementDriveApplyView,
    CollegePlacementDriveDetailView,
    CollegePlacementDriveListView,
)

urlpatterns = [
    # College & TPO Portal
    path("college/cohort/", CollegeCohortAnalyticsView.as_view(), name="college-cohort-analytics"),
    path("college/drives/", CollegePlacementDriveListView.as_view(), name="college-drives-list"),
    path("college/drives/<uuid:pk>/", CollegePlacementDriveDetailView.as_view(), name="college-drive-detail"),
    path("college/drives/<uuid:pk>/apply/", CollegePlacementDriveApplyView.as_view(), name="college-drive-apply"),
    path("college/applications/", CollegeDriveApplicationListView.as_view(), name="college-drive-applications-list"),
    path("college/applications/<uuid:pk>/", CollegeDriveApplicationDetailView.as_view(), name="college-drive-application-detail"),
    # Admin System Metrics & TPO Provisioning
    path("admin/metrics/", AdminSystemMetricsView.as_view(), name="admin-system-metrics"),
    path("admin/tpo/provision/", AdminTPOProvisionView.as_view(), name="admin-tpo-provision"),
]
