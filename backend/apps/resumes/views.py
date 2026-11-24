from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.careers.selectors import get_primary_goal
from apps.resumes.analyzer import analyze_resume_content
from apps.resumes.models import Resume
from apps.resumes.serializers import ResumeDraftInputSerializer, ResumeSerializer
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


class ResumeListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="resumes_list",
        responses={200: ResumeSerializer(many=True)},
        summary="List student's résumés",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        resumes = Resume.objects.filter(profile=profile, deleted_at__isnull=True).order_by("-is_primary", "-created_at")
        return Response(ResumeSerializer(resumes, many=True).data)

    @extend_schema(
        operation_id="resumes_create",
        request=ResumeDraftInputSerializer,
        responses={201: ResumeSerializer},
        summary="Create or draft a résumé and trigger deterministic ATS analysis",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = ResumeDraftInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raw_content = serializer.validated_data["raw_content"]
        sections = serializer.validated_data.get("sections", {})
        title = serializer.validated_data.get("title", "My Professional Résumé")
        is_primary = serializer.validated_data.get("is_primary", True)

        # Retrieve target role for keyword matching
        goal = get_primary_goal(profile)
        target_role = goal.role if goal else None

        # Execute deterministic ATS analysis
        analysis = analyze_resume_content(raw_content, sections, target_role)

        if is_primary:
            Resume.objects.filter(profile=profile, is_primary=True).update(is_primary=False)

        resume = Resume.objects.create(
            profile=profile,
            title=title,
            raw_content=raw_content,
            sections=sections,
            ats_score=analysis["ats_score"],
            ats_feedback=analysis,
            is_primary=is_primary,
        )

        return Response(ResumeSerializer(resume).data, status=status.HTTP_201_CREATED)


class ResumeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, user, pk):
        profile = _get_student_profile(user)
        return get_object_or_404(Resume, pk=pk, profile=profile, deleted_at__isnull=True)

    @extend_schema(
        operation_id="resumes_detail",
        responses={200: ResumeSerializer},
        summary="Get résumé detail",
    )
    def get(self, request, pk):
        resume = self.get_object(request.user, pk)
        return Response(ResumeSerializer(resume).data)

    @extend_schema(
        operation_id="resumes_delete",
        summary="Soft delete a résumé",
    )
    def delete(self, request, pk):
        resume = self.get_object(request.user, pk)
        resume.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ResumeAnalysisView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="resumes_analysis_get",
        summary="Get detailed ATS analysis breakdown for a résumé",
    )
    def get(self, request, pk):
        profile = _get_student_profile(request.user)
        resume = get_object_or_404(Resume, pk=pk, profile=profile, deleted_at__isnull=True)
        return Response(resume.ats_feedback)
