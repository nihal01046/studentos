from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

from apps.jobs.matcher import compute_job_match
from apps.jobs.models import JobApplication, VerifiedJob
from apps.jobs.serializers import (
    JobApplicationSerializer,
    JobApplicationUpdateSerializer,
    VerifiedJobDetailSerializer,
    VerifiedJobListSerializer,
)
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


class VerifiedJobListView(APIView):
    permission_classes = [IsAuthenticated]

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
        queryset = VerifiedJob.objects.filter(is_active=True, deleted_at__isnull=True, is_demo=False).select_related("role")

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


class VerifiedJobDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="jobs_detail",
        responses={200: VerifiedJobDetailSerializer},
        summary="Get verified job detail with matched and missing skill breakdown",
    )
    def get(self, request, pk):
        profile = _get_student_profile(request.user)
        job = get_object_or_404(
            VerifiedJob.objects.prefetch_related("skills_required"),
            pk=pk,
            is_active=True,
            deleted_at__isnull=True,
            is_demo=False,
        )
        match_res = compute_job_match(profile, job)
        job.match_detail = match_res

        return Response(VerifiedJobDetailSerializer(job).data)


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
        job = get_object_or_404(VerifiedJob, pk=job_id, is_active=True, deleted_at__isnull=True, is_demo=False)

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
