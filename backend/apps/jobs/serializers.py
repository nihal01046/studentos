from rest_framework import serializers
from apps.careers.serializers import SkillSerializer
from apps.jobs.models import JobApplication, VerifiedJob


class VerifiedJobListSerializer(serializers.ModelSerializer):
    match_score = serializers.IntegerField(read_only=True, default=0)
    role_title = serializers.CharField(source="role.title", read_only=True)

    class Meta:
        model = VerifiedJob
        fields = [
            "id",
            "title",
            "company_name",
            "company_logo_url",
            "role_title",
            "location",
            "work_mode",
            "salary_min",
            "salary_max",
            "currency",
            "source_verified",
            "is_demo",
            "match_score",
            "created_at",
        ]
        read_only_fields = fields


class VerifiedJobDetailSerializer(serializers.ModelSerializer):
    skills_required = SkillSerializer(many=True, read_only=True)
    match_detail = serializers.DictField(read_only=True)
    role_title = serializers.CharField(source="role.title", read_only=True)

    class Meta:
        model = VerifiedJob
        fields = [
            "id",
            "title",
            "company_name",
            "company_logo_url",
            "role_title",
            "location",
            "work_mode",
            "salary_min",
            "salary_max",
            "currency",
            "source_verified",
            "is_demo",
            "source_url",
            "description",
            "skills_required",
            "match_detail",
            "created_at",
        ]
        read_only_fields = fields


class JobApplicationSerializer(serializers.ModelSerializer):
    job = VerifiedJobListSerializer(read_only=True)
    job_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = JobApplication
        fields = [
            "id",
            "job",
            "job_id",
            "status",
            "applied_date",
            "match_score",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "match_score", "created_at", "updated_at"]


class JobApplicationUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=JobApplication.STATUS_CHOICES)
    notes = serializers.CharField(required=False, allow_blank=True)
