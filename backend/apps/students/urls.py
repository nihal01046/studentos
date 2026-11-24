from django.urls import path
from apps.students import views

urlpatterns = [
    path("", views.ProfileDetailView.as_view(), name="profile-detail"),
    path("<uuid:profile_id>/", views.ProfileDetailByIdView.as_view(), name="profile-detail-by-id"),
    path("preferences/", views.ProfilePreferencesView.as_view(), name="profile-preferences"),
    path("onboarding/", views.OnboardingView.as_view(), name="profile-onboarding"),
    path("onboarding/step/", views.OnboardingStepView.as_view(), name="profile-onboarding-step"),
    path("onboarding/complete/", views.OnboardingCompleteView.as_view(), name="profile-onboarding-complete"),
    # Reference Autocomplete Endpoints
    path("reference/skills/", views.ReferenceSkillsView.as_view(), name="ref-skills"),
    path("reference/roles/", views.ReferenceRolesView.as_view(), name="ref-roles"),
    path("reference/colleges/", views.ReferenceCollegesView.as_view(), name="ref-colleges"),
]
