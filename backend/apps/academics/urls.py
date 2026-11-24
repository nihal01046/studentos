from django.urls import path
from apps.academics.views import (
    AssignmentListCreateView,
    ExamListCreateView,
    ExamPlanView,
    SubjectDetailView,
    SubjectListCreateView,
    UpcomingDeadlinesView,
)

urlpatterns = [
    path("academics/subjects/", SubjectListCreateView.as_view(), name="academics-subjects-list"),
    path("academics/subjects/<uuid:pk>/", SubjectDetailView.as_view(), name="academics-subject-detail"),
    path("academics/assignments/", AssignmentListCreateView.as_view(), name="academics-assignments-list"),
    path("academics/exams/", ExamListCreateView.as_view(), name="academics-exams-list"),
    path("academics/deadlines/", UpcomingDeadlinesView.as_view(), name="academics-deadlines"),
    path("academics/exams/<uuid:pk>/plan/", ExamPlanView.as_view(), name="academics-exam-plan"),
]
