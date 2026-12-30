from django.http import Http404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.students.models import ReferenceCollege, StudentProfile
from apps.students.onboarding import (
    complete_onboarding,
    get_onboarding_summary,
    save_step_data,
)
from apps.students.serializers import (
    OnboardingStepPayloadSerializer,
    ProfilePreferencesSerializer,
    ReferenceCollegeSerializer,
    StudentProfileSerializer,
)

CURATED_SKILLS = [
    {"name": "Python", "slug": "python", "category": "language"},
    {"name": "JavaScript", "slug": "javascript", "category": "language"},
    {"name": "TypeScript", "slug": "typescript", "category": "language"},
    {"name": "Java", "slug": "java", "category": "language"},
    {"name": "C++", "slug": "cpp", "category": "language"},
    {"name": "SQL", "slug": "sql", "category": "database"},
    {"name": "React", "slug": "react", "category": "framework"},
    {"name": "Next.js", "slug": "nextjs", "category": "framework"},
    {"name": "Django", "slug": "django", "category": "framework"},
    {"name": "Node.js", "slug": "nodejs", "category": "framework"},
    {"name": "PostgreSQL", "slug": "postgresql", "category": "database"},
    {"name": "MongoDB", "slug": "mongodb", "category": "database"},
    {"name": "Git", "slug": "git", "category": "tool"},
    {"name": "Docker", "slug": "docker", "category": "tool"},
    {"name": "AWS", "slug": "aws", "category": "tool"},
    {"name": "Data Structures & Algorithms", "slug": "dsa", "category": "concept"},
]

CURATED_ROLES = [
    {"slug": "backend-developer", "title": "Backend Developer", "family": "backend"},
    {"slug": "frontend-developer", "title": "Frontend Developer", "family": "frontend"},
    {"slug": "full-stack-developer", "title": "Full Stack Developer", "family": "fullstack"},
    {"slug": "data-analyst", "title": "Data Analyst", "family": "data"},
    {"slug": "data-scientist", "title": "Data Scientist", "family": "data"},
    {"slug": "devops-engineer", "title": "DevOps Engineer", "family": "devops"},
    {"slug": "mobile-developer", "title": "Mobile Developer", "family": "mobile"},
    {"slug": "cloud-engineer", "title": "Cloud Engineer", "family": "devops"},
]


class ProfileDetailView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated student's profile."""
    serializer_class = StudentProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(operation_id="profile_detail_current_retrieve")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(operation_id="profile_detail_current_partial_update")
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @extend_schema(operation_id="profile_detail_current_update")
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    def get_object(self):
        profile, _ = StudentProfile.objects.get_or_create(user=self.request.user)
        return profile


class ProfileDetailByIdView(generics.RetrieveUpdateAPIView):
    """Retrieve or update by explicit profile_id (enforcing 404 on cross-user access)."""
    serializer_class = StudentProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(operation_id="profile_detail_by_id_retrieve")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(operation_id="profile_detail_by_id_partial_update")
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @extend_schema(operation_id="profile_detail_by_id_update")
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    def get_object(self):
        profile, _ = StudentProfile.objects.get_or_create(user=self.request.user)
        profile_id = self.kwargs.get("profile_id")
        if profile_id and str(profile.id) != str(profile_id):
            raise Http404("Profile not found.")
        return profile


class ProfilePreferencesView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfilePreferencesSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(operation_id="profile_preferences_retrieve")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(operation_id="profile_preferences_partial_update")
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @extend_schema(operation_id="profile_preferences_update")
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    def get_object(self):
        profile, _ = StudentProfile.objects.get_or_create(user=self.request.user)
        return profile


class OnboardingView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="profile_onboarding_summary",
        responses={200: inline_serializer("OnboardingSummaryResponse", fields={"current_step": serializers.IntegerField(), "total_steps": serializers.IntegerField()})},
    )
    def get(self, request):
        profile, _ = StudentProfile.objects.get_or_create(user=request.user)
        summary = get_onboarding_summary(profile)
        return Response(summary, status=status.HTTP_200_OK)


class OnboardingStepView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="profile_onboarding_save_step",
        request=OnboardingStepPayloadSerializer,
        responses={200: inline_serializer("OnboardingStepResponse", fields={"_message": serializers.CharField()})},
    )
    def post(self, request):
        serializer = OnboardingStepPayloadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        step_num = serializer.validated_data["step"]
        step_data = serializer.validated_data["data"]

        profile, _ = StudentProfile.objects.get_or_create(user=request.user)
        summary = save_step_data(profile, step_num, step_data)

        return Response(
            {
                "onboarding": summary,
                "_message": f"Step {step_num} saved successfully.",
            },
            status=status.HTTP_200_OK,
        )


class OnboardingCompleteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="profile_onboarding_complete",
        request=None,
        responses={200: inline_serializer("OnboardingCompleteResponse", fields={"_message": serializers.CharField()})},
    )
    def post(self, request):
        profile, _ = StudentProfile.objects.get_or_create(user=request.user)
        summary = complete_onboarding(profile)
        return Response(
            {
                "onboarding": summary,
                "_message": "Onboarding completed successfully.",
            },
            status=status.HTTP_200_OK,
        )


class ReferenceSkillsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="ref_skills_list",
        responses={200: inline_serializer("RefSkillsResponse", fields={"skills": serializers.ListField()})},
    )
    def get(self, request):
        return Response({"skills": CURATED_SKILLS}, status=status.HTTP_200_OK)


class ReferenceRolesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        operation_id="ref_roles_list",
        responses={200: inline_serializer("RefRolesResponse", fields={"roles": serializers.ListField()})},
    )
    def get(self, request):
        return Response({"roles": CURATED_ROLES}, status=status.HTTP_200_OK)


class ReferenceCollegesView(generics.ListAPIView):
    serializer_class = ReferenceCollegeSerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(operation_id="ref_colleges_list")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        query = self.request.query_params.get("q", "").strip()
        qs = ReferenceCollege.objects.filter(is_verified=True).order_by("name")
        if query:
            qs = qs.filter(name__icontains=query)
        return qs
