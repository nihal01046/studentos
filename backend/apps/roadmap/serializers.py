from rest_framework import serializers
from apps.roadmap.models import Roadmap, RoadmapMilestone, RoadmapTask, TaskEvent


class RoadmapTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoadmapTask
        fields = [
            "id",
            "title",
            "description",
            "estimated_minutes",
            "skill_slug",
            "order",
            "status",
            "scheduled_date",
            "completed_at",
        ]
        read_only_fields = fields


class RoadmapMilestoneSerializer(serializers.ModelSerializer):
    tasks = RoadmapTaskSerializer(many=True, read_only=True)
    skill_name = serializers.CharField(source="skill.name", read_only=True)

    class Meta:
        model = RoadmapMilestone
        fields = [
            "id",
            "title",
            "skill_name",
            "order",
            "target_month",
            "target_level",
            "status",
            "tasks",
        ]
        read_only_fields = fields


class RoadmapSerializer(serializers.ModelSerializer):
    milestones = RoadmapMilestoneSerializer(many=True, read_only=True)
    role_title = serializers.CharField(source="role.title", read_only=True)

    class Meta:
        model = Roadmap
        fields = [
            "id",
            "title",
            "role_title",
            "is_active",
            "target_completion_date",
            "total_estimated_hours",
            "milestones",
            "created_at",
        ]
        read_only_fields = fields


class TaskEventInputSerializer(serializers.Serializer):
    event_type = serializers.ChoiceField(choices=["start", "complete", "skip", "reschedule"])
    notes = serializers.CharField(required=False, allow_blank=True, default="")
