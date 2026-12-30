"""
GO StudentOS Careers Serializers
"""

from rest_framework import serializers
from apps.careers.models import (
    CareerGoal,
    JobRole,
    JobRoleSkill,
    ReadinessSnapshot,
    Skill,
    StudentSkill,
)


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "slug", "category"]
        read_only_fields = ["id", "name", "slug", "category"]


class StudentSkillSerializer(serializers.ModelSerializer):
    skill = SkillSerializer(read_only=True)
    skill_slug = serializers.SlugField(write_only=True, required=False)

    class Meta:
        model = StudentSkill
        fields = [
            "id",
            "skill",
            "skill_slug",
            "level",
            "provenance",
            "evidence",
            "last_used_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class StudentSkillItemInputSerializer(serializers.Serializer):
    skill_slug = serializers.SlugField()
    level = serializers.IntegerField(min_value=0, max_value=100)
    provenance = serializers.ChoiceField(
        choices=StudentSkill.PROVENANCE_CHOICES,
        default="self",
        required=False,
    )
    last_used_at = serializers.DateField(required=False, allow_null=True)


class StudentSkillBulkUpdateSerializer(serializers.Serializer):
    skills = serializers.ListSerializer(child=StudentSkillItemInputSerializer())


class JobRoleSkillSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="skill.name", read_only=True)
    slug = serializers.CharField(source="skill.slug", read_only=True)
    category = serializers.CharField(source="skill.category", read_only=True)

    class Meta:
        model = JobRoleSkill
        fields = ["id", "name", "slug", "category", "required_level", "weight", "is_core"]
        read_only_fields = fields


class JobRoleListSerializer(serializers.ModelSerializer):
    skills_count = serializers.IntegerField(source="role_skills.count", read_only=True)

    class Meta:
        model = JobRole
        fields = ["id", "slug", "title", "family", "is_active", "skills_count"]
        read_only_fields = fields


class JobRoleDetailSerializer(serializers.ModelSerializer):
    required_skills = JobRoleSkillSerializer(source="role_skills", many=True, read_only=True)

    class Meta:
        model = JobRole
        fields = ["id", "slug", "title", "family", "description", "is_active", "required_skills"]
        read_only_fields = fields


class CareerGoalSerializer(serializers.ModelSerializer):
    role = JobRoleListSerializer(read_only=True)
    role_slug = serializers.SlugField(write_only=True, required=False)

    class Meta:
        model = CareerGoal
        fields = ["id", "role", "role_slug", "is_primary", "target_date", "notes", "created_at"]
        read_only_fields = ["id", "is_primary", "created_at"]


class CareerGoalInputSerializer(serializers.Serializer):
    role_slug = serializers.SlugField(required=True)
    target_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, max_length=500)


class ReadinessSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReadinessSnapshot
        fields = [
            "id",
            "snapshot_date",
            "score",
            "confidence",
            "weights_version",
            "components",
            "drivers",
            "created_at",
        ]
        read_only_fields = fields
