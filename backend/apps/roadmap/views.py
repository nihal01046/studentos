from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.roadmap.generator import (
    generate_roadmap_for_profile,
    get_daily_actions,
    handle_task_event,
)
from apps.roadmap.models import Roadmap
from apps.roadmap.serializers import RoadmapSerializer, TaskEventInputSerializer
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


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

        return Response(RoadmapSerializer(roadmap).data)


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
        return Response(RoadmapSerializer(roadmap).data, status=status.HTTP_200_OK)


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
