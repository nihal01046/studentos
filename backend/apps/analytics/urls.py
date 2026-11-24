from django.urls import path
from apps.analytics.views import (
    AnalyticsActivityView,
    AnalyticsLogActivityView,
    AnalyticsOverviewView,
)

urlpatterns = [
    path("overview/", AnalyticsOverviewView.as_view(), name="analytics-overview"),
    path("activity/", AnalyticsActivityView.as_view(), name="analytics-activity"),
    path("log-activity/", AnalyticsLogActivityView.as_view(), name="analytics-log-activity"),
]
