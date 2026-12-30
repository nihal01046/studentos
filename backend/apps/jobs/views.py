from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

from apps.common.permissions import IsTPOOrAdmin
from apps.jobs.matcher import compute_job_match
from apps.jobs.models import JobApplication, VerifiedJob
from apps.jobs.serializers import (
    JobApplicationSerializer,
    JobApplicationUpdateSerializer,
    VerifiedJobDetailSerializer,
    VerifiedJobListSerializer,
    VerifiedJobWriteSerializer,
)
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


def _is_admin(user) -> bool:
    return bool(getattr(user, "role", None) == "admin" or getattr(user, "is_superuser", False))


def _visible_jobs_qs(user, profile: StudentProfile):
    base = VerifiedJob.objects.filter(is_active=True, deleted_at__isnull=True, is_demo=False).select_related(
        "role", "college"
    )
    if _is_admin(user):
        return base
    if profile.college_id:
        return base.filter(Q(college__isnull=True) | Q(college_id=profile.college_id))
    return base.filter(college__isnull=True)


def _get_manageable_job_or_404(user, profile: StudentProfile, pk) -> VerifiedJob:
    job = get_object_or_404(
        VerifiedJob.objects.prefetch_related("skills_required").select_related("role", "college"),
        pk=pk,
        deleted_at__isnull=True,
        is_demo=False,
    )
    if _is_admin(user):
        return job
    if getattr(user, "role", None) == "tpo" and profile.college_id and job.college_id == profile.college_id:
        return job
    raise NotFound("Verified job not found for your college.")


class VerifiedJobListView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsTPOOrAdmin()]
        return [IsAuthenticated()]

    @extend_schema(
        operation_id="jobs_list",
        parameters=[
            OpenApiParameter("q", OpenApiTypes.STR, description="Search keyword in title, company, description"),
            OpenApiParameter("role", OpenApiTypes.STR, description="Job role slug filter"),
            OpenApiParameter("location", OpenApiTypes.STR, description="Location filter"),
            OpenApiParameter("work_mode", OpenApiTypes.STR, description="remote, onsite, hybrid"),
        ],
        responses={200: VerifiedJobListSerializer(many=True)},
        summary="List verified job openings with student match scores",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        queryset = _visible_jobs_qs(request.user, profile)

        q = request.query_params.get("q")
        if q:
            queryset = queryset.filter(
                Q(title__icontains=q) | Q(company_name__icontains=q) | Q(description__icontains=q)
            )

        role_slug = request.query_params.get("role")
        if role_slug:
            queryset = queryset.filter(role__slug=role_slug)

        location = request.query_params.get("location")
        if location:
            queryset = queryset.filter(location__icontains=location)

        work_mode = request.query_params.get("work_mode")
        if work_mode:
            queryset = queryset.filter(work_mode=work_mode)

        jobs = list(queryset[:50])

        # Compute match score for each job
        for job in jobs:
            match_res = compute_job_match(profile, job)
            job.match_score = match_res["match_score"]

        # Sort jobs by match score descending
        jobs.sort(key=lambda j: -j.match_score)

        return Response(VerifiedJobListSerializer(jobs, many=True).data)

    @extend_schema(
        operation_id="jobs_create",
        request=VerifiedJobWriteSerializer,
        responses={201: VerifiedJobDetailSerializer},
        summary="Create a verified job opening (TPO for own college, or Admin)",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = VerifiedJobWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vd = serializer.validated_data

        requested_college = vd.get("college_obj")
        requested_global = bool(vd.get("is_global", False))

        if _is_admin(request.user):
            target_college = None if requested_global else (requested_college or None)
        else:
            if requested_global:
                raise PermissionDenied("Only administrators can publish global platform-wide jobs.")
            if not profile.college_id:
                raise ValidationError({"college_id": ["Your TPO profile must be assigned to a college before posting jobs."]})
            if requested_college and requested_college.id != profile.college_id:
                raise PermissionDenied("You cannot post verified jobs for another college.")
            target_college = profile.college

        job = VerifiedJob.objects.create(
            title=vd["title"],
            company_name=vd["company_name"],
            company_logo_url=vd.get("company_logo_url", ""),
            role=vd.get("role"),
            college=target_college,
            posted_by=request.user,
            location=vd["location"],
            work_mode=vd.get("work_mode", "hybrid"),
            salary_min=vd.get("salary_min"),
            salary_max=vd.get("salary_max"),
            currency=vd.get("currency", "INR"),
            source_verified=True,
            is_demo=False,
            source_url=vd.get("source_url", ""),
            description=vd["description"],
            is_active=vd.get("is_active", True),
        )
        skills = vd.get("skills") or []
        if skills:
            job.skills_required.set(skills)
        job.match_detail = compute_job_match(profile, job)
        return Response(VerifiedJobDetailSerializer(job).data, status=status.HTTP_201_CREATED)


class VerifiedJobDetailView(APIView):
    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [IsAuthenticated(), IsTPOOrAdmin()]
        return [IsAuthenticated()]

    @extend_schema(
        operation_id="jobs_detail",
        responses={200: VerifiedJobDetailSerializer},
        summary="Get verified job detail with matched and missing skill breakdown",
    )
    def get(self, request, pk):
        profile = _get_student_profile(request.user)
        job = get_object_or_404(
            _visible_jobs_qs(request.user, profile).prefetch_related("skills_required"),
            pk=pk,
        )
        match_res = compute_job_match(profile, job)
        job.match_detail = match_res

        return Response(VerifiedJobDetailSerializer(job).data)

    @extend_schema(
        operation_id="jobs_update",
        request=VerifiedJobWriteSerializer,
        responses={200: VerifiedJobDetailSerializer},
        summary="Update a verified job opening (TPO of owning college or Admin only)",
    )
    def patch(self, request, pk):
        profile = _get_student_profile(request.user)
        job = _get_manageable_job_or_404(request.user, profile, pk)

        serializer = VerifiedJobWriteSerializer(instance=job, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        vd = serializer.validated_data

        for field in (
            "title",
            "company_name",
            "company_logo_url",
            "role",
            "location",
            "work_mode",
            "salary_min",
            "salary_max",
            "currency",
            "source_url",
            "description",
            "is_active",
        ):
            if field in vd:
                setattr(job, field, vd[field])

        if "college_obj" in vd or "is_global" in vd:
            if not _is_admin(request.user):
                requested_college = vd.get("college_obj")
                if vd.get("is_global") or (requested_college and requested_college.id != profile.college_id):
                    raise PermissionDenied("TPOs cannot reassign jobs outside their assigned college.")
            else:
                job.college = None if vd.get("is_global") else vd.get("college_obj", job.college)

        job.save()
        if "skills" in vd:
            job.skills_required.set(vd["skills"])

        job.match_detail = compute_job_match(profile, job)
        return Response(VerifiedJobDetailSerializer(job).data)

    @extend_schema(
        operation_id="jobs_delete",
        responses={204: None},
        summary="Archive/soft-delete a verified job opening (TPO of owning college or Admin only)",
    )
    def delete(self, request, pk):
        profile = _get_student_profile(request.user)
        job = _get_manageable_job_or_404(request.user, profile, pk)
        job.is_active = False
        job.save(update_fields=["is_active", "updated_at"])
        job.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class JobApplicationListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="jobs_applications_list",
        responses={200: JobApplicationSerializer(many=True)},
        summary="List student's tracked job applications",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        apps = JobApplication.objects.filter(
            profile=profile,
            deleted_at__isnull=True,
        ).select_related("job", "job__role").order_by("-updated_at")
        return Response(JobApplicationSerializer(apps, many=True).data)

    @extend_schema(
        operation_id="jobs_applications_create",
        request=JobApplicationSerializer,
        responses={201: JobApplicationSerializer},
        summary="Save or apply to a verified job opening",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = JobApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        job_id = serializer.validated_data["job_id"]
        job = get_object_or_404(_visible_jobs_qs(request.user, profile), pk=job_id)

        status_val = serializer.validated_data.get("status", "saved")
        applied_date = timezone.now().date() if status_val == "applied" else serializer.validated_data.get("applied_date")

        match_res = compute_job_match(profile, job)

        app_obj, created = JobApplication.objects.update_or_create(
            profile=profile,
            job=job,
            deleted_at__isnull=True,
            defaults={
                "status": status_val,
                "applied_date": applied_date,
                "match_score": match_res["match_score"],
                "notes": serializer.validated_data.get("notes", ""),
            },
        )

        return Response(JobApplicationSerializer(app_obj).data, status=status.HTTP_201_CREATED)


class JobApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, user, pk):
        profile = _get_student_profile(user)
        return get_object_or_404(JobApplication, pk=pk, profile=profile, deleted_at__isnull=True)

    @extend_schema(
        operation_id="jobs_application_update",
        request=JobApplicationUpdateSerializer,
        responses={200: JobApplicationSerializer},
        summary="Update application funnel status (applied, interviewing, offered, rejected)",
    )
    def patch(self, request, pk):
        app_obj = self.get_object(request.user, pk)
        serializer = JobApplicationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data["status"]
        app_obj.status = new_status
        if "notes" in serializer.validated_data:
            app_obj.notes = serializer.validated_data["notes"]
        if new_status == "applied" and not app_obj.applied_date:
            app_obj.applied_date = timezone.now().date()

        app_obj.save()
        return Response(JobApplicationSerializer(app_obj).data)

    @extend_schema(
        operation_id="jobs_application_delete",
        summary="Remove tracked application",
    )
    def delete(self, request, pk):
        app_obj = self.get_object(request.user, pk)
        app_obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class JobFunnelStatsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="jobs_funnel_stats",
        summary="Get application funnel metrics",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        counts = (
            JobApplication.objects.filter(profile=profile, deleted_at__isnull=True)
            .values("status")
            .annotate(count=Count("id"))
        )
        funnel = {
            "saved": 0,
            "applied": 0,
            "screening": 0,
            "interviewing": 0,
            "offered": 0,
            "rejected": 0,
            "total": 0,
        }
        for item in counts:
            st = item["status"]
            cnt = item["count"]
            funnel[st] = cnt
            funnel["total"] += cnt

        return Response(funnel)
