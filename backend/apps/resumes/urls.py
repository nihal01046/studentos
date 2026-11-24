from django.urls import path
from apps.resumes.views import ResumeAnalysisView, ResumeDetailView, ResumeListCreateView

urlpatterns = [
    path("resumes/", ResumeListCreateView.as_view(), name="resumes-list"),
    path("resumes/<uuid:pk>/", ResumeDetailView.as_view(), name="resumes-detail"),
    path("resumes/<uuid:pk>/analysis/", ResumeAnalysisView.as_view(), name="resumes-analysis"),
]
