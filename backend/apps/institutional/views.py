from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.common.permissions import IsAdminRole, IsTPOOrAdmin
from apps.institutional.aggregators import (
    compute_cohort_readiness_distribution,
    compute_cohort_skill_gaps,
    get_system_admin_metrics,
)
from apps.institutional.management.commands.provision_tpo import assign_tpo_role
from apps.institutional.models import CollegePlacementDrive, DriveApplication
from apps.institutional.serializers import (
    CollegePlacementDriveCreateSerializer,
    CollegePlacementDriveSerializer,
    CollegePlacementDriveUpdateSerializer,
    DriveApplicationSerializer,
    DriveApplicationStatusUpdateSerializer,
    DriveApplySerializer,
    TPOProvisionInputSerializer,
)
from apps.students.models import ReferenceCollege, StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


def _is_admin(user) -> bool:
    return bool(getattr(user, "role", None) == "admin" or getattr(user, "is_superuser", False))


def _visible_drives_qs(user, profile: StudentProfile):
    base = CollegePlacementDrive.objects.filter(deleted_at__isnull=True)
    if _is_admin(user):
        return base
    if profile.college_id:
        return base.filter(Q(is_global=True) | Q(college_id=profile.college_id))
    return base.filter(is_global=True)


def _get_manageable_drive_or_404(user, profile: StudentProfile, pk) -> CollegePlacementDrive:
    drive = get_object_or_404(CollegePlacementDrive, pk=pk, deleted_at__isnull=True)
    if _is_admin(user):
        return drive
    # TPOs can manage only drives explicitly belonging to their own assigned college
    if profile.college_id and drive.college_id == profile.college_id and not drive.is_global:
        return drive
    raise NotFound("Placement drive not found for your college.")


class CollegeCohortAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="college_cohort_analytics",
        summary="Get aggregate, privacy-preserving readiness distributions and top skill gaps for student cohort",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        course = request.query_params.get("course") or profile.course

        if _is_admin(request.user):
            requested_college_id = request.query_params.get("college_id") or profile.college_id
            distribution = compute_cohort_readiness_distribution(college_id=requested_college_id, course=course)
            top_gaps = compute_cohort_skill_gaps(college_id=requested_college_id)
            college_name = profile.college.name if profile.college else "Platform Cohort"
        elif profile.college_id:
            distribution = compute_cohort_readiness_distribution(college_id=profile.college_id, course=course)
            top_gaps = compute_cohort_skill_gaps(college_id=profile.college_id)
            college_name = profile.college.name
        else:
            # Never leak global cross-college student metrics to an unaffiliated user
            distribution = {
                "total_students": 0,
                "average_readiness": 0.0,
                "median_readiness": 0.0,
                "quartiles": {
                    "0_25": {"count": 0, "percentage": 0.0},
                    "26_50": {"count": 0, "percentage": 0.0},
                    "51_75": {"count": 0, "percentage": 0.0},
                    "76_100": {"count": 0, "percentage": 0.0},
                },
                "small_sample_warning": True,
            }
            top_gaps = []
            college_name = profile.college_name_override or "No College Assigned"

        return Response({
            "college_name": college_name,
            "distribution": distribution,
            "top_skill_gaps": top_gaps,
        })


class CollegePlacementDriveListView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsTPOOrAdmin()]
        return [IsAuthenticated()]

    @extend_schema(
        operation_id="college_drives_list",
        responses={200: CollegePlacementDriveSerializer(many=True)},
        summary="List upcoming and active college placement drives scoped to the student's college",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        drives = _visible_drives_qs(request.user, profile).select_related("college").order_by("drive_date")
        serializer = CollegePlacementDriveSerializer(drives, many=True, context={"profile": profile})
        return Response(serializer.data)

    @extend_schema(
        operation_id="college_drives_create",
        request=CollegePlacementDriveCreateSerializer,
        responses={201: CollegePlacementDriveSerializer},
        summary="Create a new college placement drive (TPO or Admin only)",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = CollegePlacementDriveCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        requested_college = serializer.validated_data.get("college")
        requested_global = bool(serializer.validated_data.get("is_global", False))

        if _is_admin(request.user):
            target_college = requested_college or profile.college
            is_global = requested_global
            if not is_global and not target_college:
                raise ValidationError({"college": ["Select a college or mark the drive as global."]})
        else:
            if requested_global:
                raise PermissionDenied("Only administrators may create global cross-college drives.")
            if not profile.college_id:
                raise ValidationError({"college": ["Your TPO profile must be linked to a college before posting a drive."]})
            if requested_college and requested_college.id != profile.college_id:
                raise PermissionDenied("You cannot create placement drives for another college.")
            target_college = profile.college
            is_global = False

        drive = CollegePlacementDrive.objects.create(
            college=None if is_global else target_college,
            is_global=is_global,
            company_name=serializer.validated_data["company_name"],
            role_title=serializer.validated_data["role_title"],
            drive_date=serializer.validated_data["drive_date"],
            eligible_courses=serializer.validated_data.get("eligible_courses", []),
            minimum_readiness_score=serializer.validated_data.get("minimum_readiness_score", 50.0),
            package_lpa=serializer.validated_data.get("package_lpa"),
            status=serializer.validated_data.get("status", "upcoming"),
            description=serializer.validated_data.get("description", ""),
        )
        return Response(
            CollegePlacementDriveSerializer(drive, context={"profile": profile}).data,
            status=status.HTTP_201_CREATED,
        )


class CollegePlacementDriveDetailView(APIView):
    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [IsAuthenticated(), IsTPOOrAdmin()]
        return [IsAuthenticated()]

    @extend_schema(
        operation_id="college_drive_retrieve",
        responses={200: CollegePlacementDriveSerializer},
        summary="Retrieve a college-scoped placement drive",
    )
    def get(self, request, pk):
        profile = _get_student_profile(request.user)
        drive = get_object_or_404(_visible_drives_qs(request.user, profile), pk=pk)
        return Response(CollegePlacementDriveSerializer(drive, context={"profile": profile}).data)

    @extend_schema(
        operation_id="college_drive_update",
        request=CollegePlacementDriveUpdateSerializer,
        responses={200: CollegePlacementDriveSerializer},
        summary="Update a college placement drive (TPO of owning college or Admin only)",
    )
    def patch(self, request, pk):
        profile = _get_student_profile(request.user)
        drive = _get_manageable_drive_or_404(request.user, profile, pk)
        serializer = CollegePlacementDriveUpdateSerializer(drive, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CollegePlacementDriveSerializer(drive, context={"profile": profile}).data)

    @extend_schema(
        operation_id="college_drive_delete",
        responses={204: None},
        summary="Soft-delete a college placement drive (TPO of owning college or Admin only)",
    )
    def delete(self, request, pk):
        profile = _get_student_profile(request.user)
        drive = _get_manageable_drive_or_404(request.user, profile, pk)
        drive.deleted_at = timezone.now()
        drive.save(update_fields=["deleted_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class CollegePlacementDriveApplyView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="college_drive_apply",
        request=DriveApplySerializer,
        responses={201: DriveApplicationSerializer},
        summary="Apply for a placement drive visible to the student's college",
    )
    def post(self, request, pk):
        profile = _get_student_profile(request.user)
        drive = get_object_or_404(_visible_drives_qs(request.user, profile), pk=pk)

        serializer = DriveApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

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


class CollegeDriveApplicationListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="college_drive_applications_list",
        responses={200: DriveApplicationSerializer(many=True)},
        summary="List student's own drive applications (or college drive applications for TPO/Admin)",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        if _is_admin(request.user):
            apps = DriveApplication.objects.filter(deleted_at__isnull=True, drive__deleted_at__isnull=True)
        elif getattr(request.user, "role", None) == "tpo" and profile.college_id:
            apps = DriveApplication.objects.filter(
                deleted_at__isnull=True,
                drive__deleted_at__isnull=True,
                drive__college_id=profile.college_id,
            )
        else:
            apps = DriveApplication.objects.filter(student=profile, deleted_at__isnull=True)
        return Response(DriveApplicationSerializer(apps.select_related("drive"), many=True).data)


class CollegeDriveApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated, IsTPOOrAdmin]

    @extend_schema(
        operation_id="college_drive_application_update",
        request=DriveApplicationStatusUpdateSerializer,
        responses={200: DriveApplicationSerializer},
        summary="Update drive application status (TPO of drive's college or Admin only)",
    )
    def patch(self, request, pk):
        profile = _get_student_profile(request.user)
        app = get_object_or_404(DriveApplication, pk=pk, deleted_at__isnull=True, drive__deleted_at__isnull=True)
        if not _is_admin(request.user):
            if not profile.college_id or app.drive.college_id != profile.college_id:
                raise NotFound("Drive application not found for your college.")

        serializer = DriveApplicationStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        app.status = serializer.validated_data["status"]
        if "notes" in serializer.validated_data:
            app.notes = serializer.validated_data["notes"]
        app.save(update_fields=["status", "notes", "updated_at"])
        return Response(DriveApplicationSerializer(app).data)


class AdminSystemMetricsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(
        operation_id="admin_system_metrics",
        summary="Retrieve aggregate platform health and operational metrics (Admin only)",
    )
    def get(self, request):
        metrics = get_system_admin_metrics()
        return Response(metrics)


class AdminTPOProvisionView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(
        operation_id="admin_tpo_provision_list",
        summary="List provisioned Training & Placement Officers and verified colleges (Admin only)",
    )
    def get(self, request):
        from apps.accounts.models import User

        tpos = (
            User.objects.filter(role="tpo", deleted_at__isnull=True)
            .select_related("profile__college")
            .order_by("email")
        )
        rows = []
        for u in tpos:
            prof = getattr(u, "profile", None)
            rows.append(
                {
                    "id": str(u.id),
                    "email": u.email,
                    "first_name": u.first_name,
                    "last_name": u.last_name,
                    "role": u.role,
                    "is_email_verified": u.is_email_verified,
                    "college_id": prof.college_id if prof else None,
                    "college_name": prof.college.name if prof and prof.college else None,
                }
            )
        return Response({"tpos": rows})

    @extend_schema(
        operation_id="admin_tpo_provision_post",
        request=TPOProvisionInputSerializer,
        summary="Assign TPO role to a registered user and bind their verified college (Admin only)",
    )
    def post(self, request):
        serializer = TPOProvisionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        college = ReferenceCollege.objects.filter(
            pk=serializer.validated_data["college_id"],
            is_verified=True,
        ).first()
        if not college:
            raise NotFound("Verified reference college not found.")

        try:
            user, profile = assign_tpo_role(
                serializer.validated_data["email"],
                college,
                verify_email=serializer.validated_data.get("verify_email", False),
            )
        except ValueError as exc:
            msg = str(exc)
            if "not found" in msg.lower():
                raise NotFound(msg)
            raise ValidationError({"email": [msg]})

        return Response(
            {
                "id": str(user.id),
                "email": user.email,
                "role": user.role,
                "is_email_verified": user.is_email_verified,
                "college_id": profile.college_id,
                "college_name": profile.college.name if profile.college else None,
            },
            status=status.HTTP_200_OK,
        )
