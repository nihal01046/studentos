import datetime
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.analytics.engine import (
    compute_streaks,
    compute_velocity_metrics,
    record_student_daily_activity,
)
from apps.analytics.models import DailyRollup, StudentStreak
from apps.analytics.serializers import (
    DailyRollupSerializer,
    LogActivityInputSerializer,
    StudentStreakSerializer,
)
from apps.careers.selectors import get_readiness_for_profile
from apps.students.models import StudentProfile


def _get_student_profile(user) -> StudentProfile:
    profile = StudentProfile.objects.filter(user=user, deleted_at__isnull=True).first()
    if not profile:
        raise NotFound("Student profile not found.")
    return profile


class AnalyticsOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="analytics_overview_get",
        summary="Get overall analytics: active streaks, velocity metrics, and readiness trajectory",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        today = datetime.date.today()

        # Fetch or compute streak
        streak_obj = StudentStreak.objects.filter(student=profile).first()
        if not streak_obj:
            active_dates = [
                r.date for r in DailyRollup.objects.filter(student=profile, deleted_at__isnull=True)
                if (r.tasks_completed > 0 or r.minutes_studied > 0 or r.dsa_problems_solved > 0 or r.interviews_completed > 0)
            ]
            streak_data = compute_streaks(active_dates, today=today)
            streak_obj = StudentStreak.objects.create(
                student=profile,
                current_streak=streak_data["current_streak"],
                longest_streak=streak_data["longest_streak"],
                total_active_days=streak_data["total_active_days"],
                last_active_date=streak_data["last_active_date"],
            )

        # Rollups
        all_rollups = list(DailyRollup.objects.filter(student=profile, deleted_at__isnull=True).order_by("-date"))
        velocity = compute_velocity_metrics(all_rollups, today=today)
        readiness = get_readiness_for_profile(profile)

        return Response({
            "streaks": StudentStreakSerializer(streak_obj).data,
            "velocity": velocity,
            "current_readiness": {
                "score": readiness.get("score", 50),
                "confidence": readiness.get("confidence", "low"),
            },
        })


class AnalyticsActivityView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="analytics_activity_list",
        responses={200: DailyRollupSerializer(many=True)},
        summary="Get activity calendar matrix for past N days",
    )
    def get(self, request):
        profile = _get_student_profile(request.user)
        try:
            days = min(90, max(7, int(request.query_params.get("days", 30))))
        except ValueError:
            days = 30

        since_date = datetime.date.today() - datetime.timedelta(days=days)
        rollups = DailyRollup.objects.filter(
            student=profile,
            date__gte=since_date,
            deleted_at__isnull=True,
        ).order_by("date")

        return Response(DailyRollupSerializer(rollups, many=True).data)


class AnalyticsLogActivityView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="analytics_log_activity",
        request=LogActivityInputSerializer,
        responses={200: DailyRollupSerializer},
        summary="Log daily study minutes or manually record milestone activity",
    )
    def post(self, request):
        profile = _get_student_profile(request.user)
        serializer = LogActivityInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        target_date = data.get("date") or datetime.date.today()

        readiness = get_readiness_for_profile(profile)
        current_score = readiness.get("score")

        rollup = record_student_daily_activity(
            profile=profile,
            date=target_date,
            tasks_completed=data.get("tasks_completed", 0),
            tasks_skipped=data.get("tasks_skipped", 0),
            minutes_studied=data.get("minutes_studied", 0),
            dsa_solved=data.get("dsa_solved", 0),
            interviews=data.get("interviews", 0),
            readiness_score=current_score,
        )

        streak = StudentStreak.objects.get(student=profile)

        return Response({
            "rollup": DailyRollupSerializer(rollup).data,
            "streak": StudentStreakSerializer(streak).data,
        }, status=status.HTTP_200_OK)
