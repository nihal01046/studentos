"""
GO StudentOS Careers, Skills, and Readiness URL Configuration
"""

from django.urls import path
from apps.careers.views import (
    CareerGoalView,
    GapAnalysisView,
    GapSummaryView,
    JobRoleDetailView,
    JobRoleListView,
    ReadinessHistoryView,
    ReadinessSnapshotView,
    ReadinessView,
    SkillCatalogListView,
    SkillQuizSubmitView,
    SkillQuizView,
    StudentSkillDetailView,
    StudentSkillsView,
)

urlpatterns = [
    # Skills
    path("skills/mine/", StudentSkillsView.as_view(), name="student-skills"),
    path("skills/mine/<slug:slug>/", StudentSkillDetailView.as_view(), name="student-skill-detail"),
    path("skills/quiz/<slug:slug>/", SkillQuizView.as_view(), name="skill-quiz-get"),
    path("skills/quiz/<slug:slug>/submit/", SkillQuizSubmitView.as_view(), name="skill-quiz-submit"),
    path("careers/skills/", SkillCatalogListView.as_view(), name="careers-skills-list"),
    # Careers & Roles
    path("careers/roles/", JobRoleListView.as_view(), name="careers-roles-list"),
    path("careers/roles/<slug:slug>/", JobRoleDetailView.as_view(), name="careers-roles-detail"),
    path("careers/goal/", CareerGoalView.as_view(), name="careers-goal"),
    path("careers/gaps/", GapAnalysisView.as_view(), name="careers-gaps"),
    path("careers/gaps/summary/", GapSummaryView.as_view(), name="careers-gaps-summary"),
    # Readiness
    path("readiness/", ReadinessView.as_view(), name="readiness"),
    path("readiness/snapshot/", ReadinessSnapshotView.as_view(), name="readiness-snapshot"),
    path("readiness/history/", ReadinessHistoryView.as_view(), name="readiness-history"),
]
