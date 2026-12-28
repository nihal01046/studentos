from rest_framework import serializers
from apps.interviews.models import (
    DSAPracticeProblem,
    DSASubmission,
    InterviewMessage,
    InterviewSession,
    MentorMessage,
)


class InterviewMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewMessage
        fields = ["id", "role", "content", "created_at"]
        read_only_fields = fields


class InterviewSessionSerializer(serializers.ModelSerializer):
    messages = InterviewMessageSerializer(many=True, read_only=True)
    role_title = serializers.CharField(source="role.title", read_only=True)

    class Meta:
        model = InterviewSession
        fields = [
            "id",
            "title",
            "role_title",
            "interview_type",
            "status",
            "overall_score",
            "technical_score",
            "communication_score",
            "rubric_feedback",
            "messages",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "overall_score",
            "technical_score",
            "communication_score",
            "rubric_feedback",
            "created_at",
        ]


class InterviewSessionStartSerializer(serializers.Serializer):
    interview_type = serializers.ChoiceField(choices=InterviewSession.TYPE_CHOICES, default="technical")


class InterviewMessageInputSerializer(serializers.Serializer):
    content = serializers.CharField(required=True)


class DSAPracticeProblemSerializer(serializers.ModelSerializer):
    class Meta:
        model = DSAPracticeProblem
        fields = ["id", "title", "slug", "difficulty", "topic", "description", "starter_code"]
        read_only_fields = fields


class DSASubmissionSerializer(serializers.ModelSerializer):
    problem_title = serializers.CharField(source="problem.title", read_only=True)
    problem_slug = serializers.CharField(source="problem.slug", read_only=True)

    class Meta:
        model = DSASubmission
        fields = [
            "id",
            "problem_title",
            "problem_slug",
            "language",
            "code",
            "status",
            "passed",
            "runtime_ms",
            "stdout",
            "stderr",
            "test_results",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "passed",
            "runtime_ms",
            "stdout",
            "stderr",
            "test_results",
            "created_at",
        ]


class DSASubmissionInputSerializer(serializers.Serializer):
    problem_id = serializers.UUIDField(required=True)
    code = serializers.CharField(required=True, allow_blank=True)
    language = serializers.CharField(default="python")


class MentorChatInputSerializer(serializers.Serializer):
    message = serializers.CharField(required=True)


class MentorMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = MentorMessage
        fields = ["id", "sender", "message", "citations", "created_at"]
        read_only_fields = fields
