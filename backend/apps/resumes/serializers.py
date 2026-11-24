from rest_framework import serializers
from apps.resumes.models import Resume


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = [
            "id",
            "title",
            "file",
            "raw_content",
            "sections",
            "ats_score",
            "ats_feedback",
            "is_primary",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "ats_score", "ats_feedback", "created_at", "updated_at"]


class ResumeDraftInputSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=150, default="My Professional Résumé")
    raw_content = serializers.CharField(required=True)
    sections = serializers.DictField(required=False, default=dict)
    is_primary = serializers.BooleanField(required=False, default=True)
