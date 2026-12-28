from django.urls import path
from apps.roadmap.views import (
    DailyActionsView,
    MilestoneEventView,
    RoadmapDetailView,
    RoadmapGenerateView,
    StudyNoteDetailView,
    StudyNotesListView,
    TaskEventView,
)

urlpatterns = [
    path("roadmap/", RoadmapDetailView.as_view(), name="roadmap-detail"),
    path("roadmap/generate/", RoadmapGenerateView.as_view(), name="roadmap-generate"),
    path("roadmap/daily/", DailyActionsView.as_view(), name="roadmap-daily-actions"),
    path("roadmap/tasks/<uuid:task_id>/event/", TaskEventView.as_view(), name="roadmap-task-event"),
    path(
        "roadmap/milestones/<uuid:milestone_id>/event/",
        MilestoneEventView.as_view(),
        name="roadmap-milestone-event",
    ),
    path("roadmap/notes/", StudyNotesListView.as_view(), name="roadmap-study-notes-list"),
    path("roadmap/notes/<slug:slug>/", StudyNoteDetailView.as_view(), name="roadmap-study-notes-detail"),
]
