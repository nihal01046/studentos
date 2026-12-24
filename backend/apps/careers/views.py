"""
StudentOS Careers & Readiness Views
"""

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

from apps.careers.models import (
    CareerGoal,
    JobRole,
    ReadinessSnapshot,
    Skill,
    StudentSkill,
)
from apps.careers.selectors import (
    get_gap_analysis_for_profile,
    get_primary_goal,
    get_readiness_for_profile,
    get_student_skills,
    upsert_daily_readiness_snapshot,
)
from apps.careers.serializers import (
    CareerGoalInputSerializer,
    CareerGoalSerializer,
    JobRoleDetailSerializer,
    JobRoleListSerializer,
    ReadinessSnapshotSerializer,
    SkillSerializer,
    StudentSkillBulkUpdateSerializer,
    StudentSkillSerializer,
)
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    """Helper to fetch active student profile or raise 404."""
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found for current user.")
    return profile


class SkillCatalogListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_skills_catalog_list",
        responses={200: SkillSerializer(many=True)},
        summary="List full catalog of skills",
    )
    def get(self, request):
        skills = Skill.objects.all().order_by("category", "name")
        return Response(SkillSerializer(skills, many=True).data)


class StudentSkillDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_skills_mine_delete",
        summary="Remove a declared skill from the student's profile",
    )
    def delete(self, request, slug):
        profile = _get_student_profile(request.user)
        student_skill = get_object_or_404(
            StudentSkill,
            profile=profile,
            skill__slug=slug,
            deleted_at__isnull=True,
        )
        student_skill.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class StudentSkillsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_skills_mine_list",
        responses={200: StudentSkillSerializer(many=True)},
        summary="List student's declared skills",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        skills = get_student_skills(profile)
        serializer = StudentSkillSerializer(skills, many=True)
        return Response(serializer.data)

    @extend_schema(
        operation_id="careers_skills_mine_update",
        request=StudentSkillBulkUpdateSerializer,
        responses={200: StudentSkillSerializer(many=True)},
        summary="Bulk update student skills",
    )
    def put(self, request):
        profile = _get_student_profile(request.user)
        serializer = StudentSkillBulkUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        items = serializer.validated_data["skills"]
        slugs = [item["skill_slug"] for item in items]
        skill_objs = {s.slug: s for s in Skill.objects.filter(slug__in=slugs)}

        missing_slugs = set(slugs) - set(skill_objs.keys())
        if missing_slugs:
            raise ValidationError(
                {"skills": [f"Unknown skill slugs: {', '.join(missing_slugs)}"]}
            )

        with transaction.atomic():
            # Update existing or create new active StudentSkills
            for item in items:
                skill_obj = skill_objs[item["skill_slug"]]
                StudentSkill.objects.update_or_create(
                    profile=profile,
                    skill=skill_obj,
                    deleted_at__isnull=True,
                    defaults={
                        "level": item["level"],
                        "provenance": item.get("provenance", "self"),
                        "last_used_at": item.get("last_used_at"),
                        "deleted_at": None,
                    },
                )

        updated_skills = get_student_skills(profile)
        return Response(
            StudentSkillSerializer(updated_skills, many=True).data,
            status=status.HTTP_200_OK,
        )


class JobRoleListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_roles_list",
        responses={200: JobRoleListSerializer(many=True)},
        summary="List active career job roles",
    )
    def get(self, request):
        roles = JobRole.objects.filter(is_active=True).prefetch_related("role_skills").order_by("title")
        return Response(JobRoleListSerializer(roles, many=True).data)


class JobRoleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_roles_detail",
        responses={200: JobRoleDetailSerializer},
        summary="Get details of a job role and its required skills",
    )
    def get(self, request, slug):
        role = get_object_or_404(
            JobRole.objects.prefetch_related("role_skills__skill"),
            slug=slug,
            is_active=True,
        )
        return Response(JobRoleDetailSerializer(role).data)


class CareerGoalView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_goal_get",
        responses={200: CareerGoalSerializer},
        summary="Get primary career goal",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        goal = get_primary_goal(profile)
        if not goal:
            return Response(None)
        return Response(CareerGoalSerializer(goal).data)

    @extend_schema(
        operation_id="careers_goal_set",
        request=CareerGoalInputSerializer,
        responses={200: CareerGoalSerializer},
        summary="Set or update primary career goal",
    )
    def put(self, request):
        profile = _get_student_profile(request.user)
        serializer = CareerGoalInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        role_slug = serializer.validated_data["role_slug"]
        role = JobRole.objects.filter(slug=role_slug, is_active=True).first()
        if not role:
            raise ValidationError({"role_slug": [f"Role with slug '{role_slug}' does not exist or is inactive."]})

        with transaction.atomic():
            # Update target_job_role_title on profile
            profile.target_job_role_title = role.title
            profile.save(update_fields=["target_job_role_title"])

            # Demote any prior primary goal and upsert new primary goal
            goal, _ = CareerGoal.objects.update_or_create(
                profile=profile,
                is_primary=True,
                defaults={
                    "role": role,
                    "target_date": serializer.validated_data.get("target_date"),
                    "notes": serializer.validated_data.get("notes", ""),
                },
            )

        return Response(CareerGoalSerializer(goal).data)


class GapAnalysisView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_gaps_get",
        parameters=[
            OpenApiParameter(
                name="role",
                description="Slug of job role to evaluate gaps against",
                required=False,
                type=OpenApiTypes.STR,
            ),
        ],
        summary="Get full skill gap analysis against role or primary career goal",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        role_slug = request.query_params.get("role")
        _, analysis = get_gap_analysis_for_profile(profile, role_slug=role_slug)
        return Response(analysis)


class GapSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_gaps_summary",
        summary="Get summary metrics of skill gaps",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        role, analysis = get_gap_analysis_for_profile(profile)
        summary = analysis.get("summary", {})
        summary["role"] = analysis.get("role")
        summary["match_score"] = analysis.get("match_score", 0.0)
        return Response(summary)


class ReadinessView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_readiness_get",
        summary="Get real-time job readiness score and component breakdown",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        readiness = get_readiness_for_profile(profile)
        return Response(readiness)


class ReadinessSnapshotView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_readiness_snapshot_create",
        responses={200: ReadinessSnapshotSerializer},
        summary="Create or update today's idempotent readiness snapshot",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        snapshot = upsert_daily_readiness_snapshot(profile)
        return Response(
            ReadinessSnapshotSerializer(snapshot).data,
            status=status.HTTP_200_OK,
        )


class ReadinessHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="careers_readiness_history_list",
        responses={200: ReadinessSnapshotSerializer(many=True)},
        summary="Get readiness snapshot history for the student",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        snapshots = ReadinessSnapshot.objects.filter(profile=profile).order_by("-snapshot_date")[:30]
        return Response(ReadinessSnapshotSerializer(snapshots, many=True).data)
