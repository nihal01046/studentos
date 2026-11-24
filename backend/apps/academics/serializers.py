from rest_framework import serializers
from apps.academics.models import Assignment, Exam, Subject, SubjectUnit


class SubjectUnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubjectUnit
        fields = ["id", "title", "order", "status"]


class SubjectSerializer(serializers.ModelSerializer):
    units = SubjectUnitSerializer(many=True, read_only=True)

    class Meta:
        model = Subject
        fields = [
            "id",
            "name",
            "code",
            "semester",
            "credits",
            "color",
            "units",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class AssignmentSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    subject_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = Assignment
        fields = [
            "id",
            "subject_id",
            "subject_name",
            "subject_code",
            "title",
            "due_date",
            "status",
            "max_marks",
            "marks_obtained",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ExamSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    subject_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = Exam
        fields = [
            "id",
            "subject_id",
            "subject_name",
            "subject_code",
            "title",
            "exam_date",
            "exam_time",
            "weight_percentage",
            "target_marks",
            "marks_obtained",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
