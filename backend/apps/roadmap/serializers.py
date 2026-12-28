from rest_framework import serializers
from apps.careers.models import StudentSkill
from apps.roadmap.models import Roadmap, RoadmapMilestone, RoadmapTask, TaskEvent
from apps.roadmap.study_notes import get_study_notes_for_skill
from apps.scoring.weights import PROVENANCE_CONFIDENCE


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
    skill_slug = serializers.SerializerMethodField()
    study_notes = serializers.SerializerMethodField()
    current_level = serializers.SerializerMethodField()
    gap_points = serializers.SerializerMethodField()
    stages = serializers.SerializerMethodField()
    completed_stages = serializers.SerializerMethodField()
    total_stages = serializers.SerializerMethodField()
    progress_percent = serializers.SerializerMethodField()

    class Meta:
        model = RoadmapMilestone
        fields = [
            "id",
            "title",
            "skill_name",
            "skill_slug",
            "order",
            "target_month",
            "target_level",
            "status",
            "current_level",
            "gap_points",
            "completed_stages",
            "total_stages",
            "progress_percent",
            "stages",
            "study_notes",
            "tasks",
        ]
        read_only_fields = fields

    def _resolve_skill_slug(self, obj) -> str:
        if obj.skill_id and obj.skill:
            return obj.skill.slug
        for task in obj.tasks.all():
            if task.skill_slug:
                return task.skill_slug
        return ""

    def _get_effective_skill_map(self, obj) -> dict:
        cache = self.context.get("_skill_effective_map") if isinstance(self.context, dict) else None
        if cache is not None:
            return cache
        profile = obj.roadmap.profile
        skill_map = {}
        for s in StudentSkill.objects.filter(
            profile=profile, deleted_at__isnull=True
        ).select_related("skill"):
            multiplier = PROVENANCE_CONFIDENCE.get(s.provenance, 0.85)
            skill_map[s.skill.slug] = round(float(s.level) * multiplier, 1)
        if isinstance(self.context, dict):
            self.context["_skill_effective_map"] = skill_map
        return skill_map

    def get_skill_slug(self, obj):
        return self._resolve_skill_slug(obj) or None

    def get_study_notes(self, obj):
        return get_study_notes_for_skill(self._resolve_skill_slug(obj))

    def get_current_level(self, obj):
        slug = self._resolve_skill_slug(obj)
        if not slug:
            return 0.0
        return self._get_effective_skill_map(obj).get(slug, 0.0)

    def get_gap_points(self, obj):
        eff = self.get_current_level(obj)
        return max(0.0, round(float(obj.target_level or 0) - float(eff), 1))

    def get_stages(self, obj):
        tasks = sorted(obj.tasks.all(), key=lambda t: t.order)
        stages = []
        total = len(tasks)
        for idx, t in enumerate(tasks):
            title_lower = (t.title or "").lower()
            if "beginner" in title_lower or "core" in title_lower:
                stage_key, label = "beginner", "Beginner Notes"
            elif "intermediate" in title_lower or "applied" in title_lower:
                stage_key, label = "intermediate", "Intermediate & Key Notes"
            elif "advanced" in title_lower or "interview" in title_lower:
                stage_key, label = "advanced", "Advanced & Interview Q&A"
            elif "practice project" in title_lower or idx == total - 1:
                stage_key, label = "practice_project", "Practice Project"
            elif idx == 0:
                stage_key, label = "beginner", "Beginner Notes"
            elif idx == 1:
                stage_key, label = "intermediate", "Intermediate & Key Notes"
            else:
                stage_key, label = "advanced", "Advanced & Interview Q&A"

            stages.append({
                "task_id": str(t.id),
                "stage_key": stage_key,
                "label": label,
                "title": t.title,
                "status": t.status,
                "order": t.order,
            })
        return stages

    def get_completed_stages(self, obj):
        return sum(1 for t in obj.tasks.all() if t.status == "completed")

    def get_total_stages(self, obj):
        return len(obj.tasks.all())

    def get_progress_percent(self, obj):
        if obj.status == "completed":
            return 100
        tasks = list(obj.tasks.all())
        if not tasks:
            return 0
        done = sum(1 for t in tasks if t.status == "completed")
        return round((done / len(tasks)) * 100)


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
    event_type = serializers.ChoiceField(
        choices=["start", "complete", "skip", "reschedule", "reopen"]
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class MilestoneEventInputSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["start", "complete", "reopen"])
