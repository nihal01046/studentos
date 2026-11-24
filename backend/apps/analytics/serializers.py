import datetime
from rest_framework import serializers
from apps.analytics.models import DailyRollup, StudentStreak


class DailyRollupSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyRollup
        fields = [
            "id",
            "date",
            "tasks_completed",
            "tasks_skipped",
            "minutes_studied",
            "dsa_problems_solved",
            "interviews_completed",
            "readiness_score",
        ]
        read_only_fields = fields


class StudentStreakSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentStreak
        fields = [
            "current_streak",
            "longest_streak",
            "total_active_days",
            "last_active_date",
        ]
        read_only_fields = fields


class LogActivityInputSerializer(serializers.Serializer):
    date = serializers.DateField(required=False, default=datetime.date.today)
    minutes_studied = serializers.IntegerField(min_value=0, default=0)
    tasks_completed = serializers.IntegerField(min_value=0, default=0)
    tasks_skipped = serializers.IntegerField(min_value=0, default=0)
    dsa_solved = serializers.IntegerField(min_value=0, default=0)
    interviews = serializers.IntegerField(min_value=0, default=0)
