from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.careers.selectors import get_readiness_for_profile
from apps.institutional.aggregators import (
    compute_cohort_readiness_distribution,
    compute_cohort_skill_gaps,
    get_system_admin_metrics,
)
from apps.institutional.models import CollegePlacementDrive, DriveApplication
from apps.institutional.serializers import (
    CollegePlacementDriveCreateSerializer,
    CollegePlacementDriveSerializer,
    DriveApplicationSerializer,
    DriveApplySerializer,
)
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


class CollegeCohortAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="college_cohort_analytics",
        summary="Get aggregate, privacy-preserving readiness distributions and top skill gaps for student cohort",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        college_id = profile.college_id
        course = request.query_params.get("course") or profile.course

        distribution = compute_cohort_readiness_distribution(college_id=college_id, course=course)
        top_gaps = compute_cohort_skill_gaps(college_id=college_id)

        college_name = profile.college.name if profile.college else (profile.college_name_override or "General Cohort")

        return Response({
            "college_name": college_name,
            "distribution": distribution,
            "top_skill_gaps": top_gaps,
        })


class CollegePlacementDriveListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="college_drives_list",
        responses={200: CollegePlacementDriveSerializer(many=True)},
        summary="List upcoming and active college placement drives",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        drives = CollegePlacementDrive.objects.filter(deleted_at__isnull=True).order_by("drive_date")
        return Response(CollegePlacementDriveSerializer(drives, many=True).data)

    @extend_schema(
        operation_id="college_drives_create",
        request=CollegePlacementDriveCreateSerializer,
        responses={201: CollegePlacementDriveSerializer},
        summary="Create a new college placement drive",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = CollegePlacementDriveCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        drive = CollegePlacementDrive.objects.create(
            college=profile.college,
            company_name=serializer.validated_data["company_name"],
            role_title=serializer.validated_data["role_title"],
            drive_date=serializer.validated_data["drive_date"],
            eligible_courses=serializer.validated_data.get("eligible_courses", []),
            minimum_readiness_score=serializer.validated_data.get("minimum_readiness_score", 50.0),
            package_lpa=serializer.validated_data.get("package_lpa"),
            status=serializer.validated_data.get("status", "upcoming"),
            description=serializer.validated_data.get("description", ""),
        )
        return Response(CollegePlacementDriveSerializer(drive).data, status=status.HTTP_201_CREATED)


class CollegePlacementDriveApplyView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="college_drive_apply",
        request=DriveApplySerializer,
        responses={201: DriveApplicationSerializer},
        summary="Apply for an upcoming institutional placement drive",
    )
    def post(self, request, pk):
        profile = _get_student_profile(request.user)
        drive = get_object_or_404(CollegePlacementDrive, pk=pk, deleted_at__isnull=True)

        serializer = DriveApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Check existing application
        app, created = DriveApplication.objects.get_or_create(
            drive=drive,
            student=profile,
            defaults={
                "status": "applied",
                "notes": serializer.validated_data.get("notes", ""),
            },
        )
        if not created and app.deleted_at:
            app.deleted_at = None
            app.status = "applied"
            app.save()

        return Response(DriveApplicationSerializer(app).data, status=status.HTTP_201_CREATED)


class AdminSystemMetricsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="admin_system_metrics",
        summary="Retrieve aggregate platform health and operational metrics",
    )
    def get(self, request):
        metrics = get_system_admin_metrics()
        return Response(metrics)
