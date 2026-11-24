from rest_framework import serializers
from apps.students.models import Education, ReferenceCollege, StudentProfile


class ReferenceCollegeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReferenceCollege
        fields = ("id", "name", "state", "city")


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = (
            "id",
            "institution_name",
            "degree",
            "field_of_study",
            "start_year",
            "end_year",
            "grade_cgpa",
            "is_current",
        )
        read_only_fields = ("id",)


class StudentProfileSerializer(serializers.ModelSerializer):
    college_details = ReferenceCollegeSerializer(source="college", read_only=True)
    educations = EducationSerializer(many=True, read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)

    class Meta:
        model = StudentProfile
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "college",
            "college_details",
            "college_name_override",
            "course",
            "branch",
            "current_year",
            "current_semester",
            "graduation_year",
            "state",
            "city",
            "timezone",
            "target_job_role_title",
            "target_salary_min",
            "target_salary_max",
            "currency",
            "preferred_work_mode",
            "preferred_locations",
            "daily_study_minutes",
            "github_username",
            "linkedin_url",
            "onboarding_step",
            "onboarding_completed",
            "onboarding_completed_at",
            "educations",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "onboarding_step",
            "onboarding_completed",
            "onboarding_completed_at",
            "created_at",
            "updated_at",
        )


class ProfilePreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfile
        fields = ("privacy_settings", "notification_settings", "locale")


class OnboardingStepPayloadSerializer(serializers.Serializer):
    step = serializers.IntegerField(min_value=1, max_value=15, required=True)
    data = serializers.DictField(required=True)
