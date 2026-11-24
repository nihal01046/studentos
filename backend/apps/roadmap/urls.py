from django.urls import path
from apps.roadmap.views import (
    DailyActionsView,
    RoadmapDetailView,
    RoadmapGenerateView,
    TaskEventView,
)

urlpatterns = [
    path("roadmap/", RoadmapDetailView.as_view(), name="roadmap-detail"),
    path("roadmap/generate/", RoadmapGenerateView.as_view(), name="roadmap-generate"),
    path("roadmap/daily/", DailyActionsView.as_view(), name="roadmap-daily-actions"),
    path("roadmap/tasks/<uuid:task_id>/event/", TaskEventView.as_view(), name="roadmap-task-event"),
]
