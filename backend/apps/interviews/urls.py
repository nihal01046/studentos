from django.urls import path
from apps.interviews.views import (
    DSAPracticeListView,
    DSASubmissionCreateView,
    InterviewEvaluateView,
    InterviewMessageCreateView,
    InterviewSessionDetailView,
    InterviewSessionListCreateView,
    MentorChatView,
)

urlpatterns = [
    # Interview Sessions
    path("interviews/", InterviewSessionListCreateView.as_view(), name="interviews-list"),
    path("interviews/<uuid:pk>/", InterviewSessionDetailView.as_view(), name="interviews-detail"),
    path("interviews/<uuid:pk>/messages/", InterviewMessageCreateView.as_view(), name="interviews-message-create"),
    path("interviews/<uuid:pk>/evaluate/", InterviewEvaluateView.as_view(), name="interviews-evaluate"),
    # DSA Practice
    path("dsa/problems/", DSAPracticeListView.as_view(), name="dsa-problems-list"),
    path("dsa/submissions/", DSASubmissionCreateView.as_view(), name="dsa-submission-create"),
    # AI Mentor
    path("mentor/chat/", MentorChatView.as_view(), name="mentor-chat"),
]
