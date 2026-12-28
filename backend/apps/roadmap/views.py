from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.careers.models import JobRoleSkill, StudentSkill
from apps.careers.selectors import get_primary_goal
from apps.roadmap.generator import (
    generate_roadmap_for_profile,
    get_daily_actions,
    handle_milestone_event,
    handle_task_event,
)
from apps.roadmap.models import Roadmap
from apps.roadmap.serializers import (
    MilestoneEventInputSerializer,
    RoadmapSerializer,
    TaskEventInputSerializer,
)
from apps.roadmap.study_notes import (
    STUDY_NOTE_CATEGORIES,
    get_study_notes_for_skill,
    list_study_notes,
)
from apps.scoring.weights import PROVENANCE_CONFIDENCE
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


def _build_roadmap_context(profile: StudentProfile) -> dict:
    skill_effective_map = {}
    for s in StudentSkill.objects.filter(
        profile=profile, deleted_at__isnull=True
    ).select_related("skill"):
        multiplier = PROVENANCE_CONFIDENCE.get(s.provenance, 0.85)
        skill_effective_map[s.skill.slug] = round(float(s.level) * multiplier, 1)

    return {
        "_skill_effective_map": skill_effective_map,
    }


class RoadmapDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="roadmap_current_get",
        responses={200: RoadmapSerializer},
        summary="Get student's active career roadmap",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        roadmap = (
            Roadmap.objects.filter(profile=profile, is_active=True, deleted_at__isnull=True)
            .prefetch_related("milestones__tasks", "milestones__skill")
            .first()
        )
        if not roadmap:
            roadmap = generate_roadmap_for_profile(profile)
            roadmap = (
                Roadmap.objects.filter(id=roadmap.id)
                .prefetch_related("milestones__tasks", "milestones__skill")
                .first()
            )

        ctx = _build_roadmap_context(profile)
        return Response(RoadmapSerializer(roadmap, context=ctx).data)


class RoadmapGenerateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="roadmap_generate_create",
        responses={200: RoadmapSerializer},
        summary="Regenerate roadmap deterministically from latest gap analysis",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        roadmap = generate_roadmap_for_profile(profile, force_regenerate=True)
        roadmap = (
            Roadmap.objects.filter(id=roadmap.id)
            .prefetch_related("milestones__tasks", "milestones__skill")
            .first()
        )
        ctx = _build_roadmap_context(profile)
        return Response(
            RoadmapSerializer(roadmap, context=ctx).data,
            status=status.HTTP_200_OK,
        )


class DailyActionsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="roadmap_daily_actions_get",
        summary="What should I do now? Exactly 3 prioritized actions sized to daily study minutes",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        actions_data = get_daily_actions(profile)
        return Response(actions_data)


class TaskEventView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="roadmap_task_event_post",
        request=TaskEventInputSerializer,
        summary="Record a task event: start, complete, skip, or reschedule",
    )
    def post(self, request, task_id):
        profile = _get_student_profile(request.user)
        serializer = TaskEventInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = handle_task_event(
                task_id=task_id,
                profile=profile,
                event_type=serializer.validated_data["event_type"],
                notes=serializer.validated_data.get("notes", ""),
            )
        except ValueError as e:
            raise NotFound(str(e))

        return Response(result, status=status.HTTP_200_OK)


class MilestoneEventView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="roadmap_milestone_event_post",
        request=MilestoneEventInputSerializer,
        summary="Start, complete, or reopen an entire roadmap milestone",
    )
    def post(self, request, milestone_id):
        profile = _get_student_profile(request.user)
        serializer = MilestoneEventInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            result = handle_milestone_event(
                milestone_id=milestone_id,
                profile=profile,
                action=serializer.validated_data["action"],
            )
        except ValueError as e:
            raise NotFound(str(e))

        return Response(result, status=status.HTTP_200_OK)


class StudyNotesListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="roadmap_study_notes_list",
        summary="List curated written study notes across all supported career skills",
    )
    def get(self, request):
        category = request.query_params.get("category")
        query = request.query_params.get("q")
        notes = list_study_notes(category=category, query=query)
        return Response(
            {
                "categories": STUDY_NOTE_CATEGORIES,
                "total": len(notes),
                "notes": notes,
            },
            status=status.HTTP_200_OK,
        )


class StudyNoteDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="roadmap_study_notes_detail",
        summary="Get curated written study notes and proficiency status for a skill",
    )
    def get(self, request, slug: str):
        note = get_study_notes_for_skill(slug)
        if not note:
            raise NotFound(f"Study notes not found for skill '{slug}'.")

        profile = _get_student_profile(request.user)

        std_skill = (
            StudentSkill.objects.filter(
                profile=profile,
                skill__slug=note["slug"],
                deleted_at__isnull=True,
            )
            .select_related("skill")
            .first()
        )
        eff_level = (
            round(
                float(std_skill.level)
                * PROVENANCE_CONFIDENCE.get(std_skill.provenance, 0.85),
                1,
            )
            if std_skill
            else 0.0
        )

        goal = get_primary_goal(profile)
        required_level = None
        if goal:
            role_skill = JobRoleSkill.objects.filter(
                role=goal.role, skill__slug=note["slug"]
            ).first()
            if role_skill:
                required_level = role_skill.required_level

        return Response(
            {
                **note,
                "student_progress": {
                    "current_level": eff_level,
                    "required_level": required_level,
                },
            },
            status=status.HTTP_200_OK,
        )
