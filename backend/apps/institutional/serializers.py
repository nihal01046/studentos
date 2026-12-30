from rest_framework import serializers
from apps.institutional.models import CollegePlacementDrive, DriveApplication


class CollegePlacementDriveSerializer(serializers.ModelSerializer):
    applications_count = serializers.SerializerMethodField()
    college_id = serializers.IntegerField(source="college.id", read_only=True, allow_null=True)
    college_name = serializers.SerializerMethodField()
    my_application_status = serializers.SerializerMethodField()

    class Meta:
        model = CollegePlacementDrive
        fields = [
            "id",
            "college_id",
            "college_name",
            "is_global",
            "company_name",
            "role_title",
            "drive_date",
            "eligible_courses",
            "minimum_readiness_score",
            "package_lpa",
            "status",
            "description",
            "applications_count",
            "my_application_status",
            "created_at",
        ]
        read_only_fields = ["id", "college_id", "college_name", "applications_count", "my_application_status", "created_at"]

    def get_applications_count(self, obj) -> int:
        return obj.applications.filter(deleted_at__isnull=True).count()

    def get_college_name(self, obj) -> str:
        if obj.is_global:
            return "All Colleges (Global Drive)"
        return obj.college.name if obj.college else "Unassigned"

    def get_my_application_status(self, obj) -> str | None:
        profile = self.context.get("profile")
        if not profile:
            return None
        app = obj.applications.filter(student=profile, deleted_at__isnull=True).first()
        return app.status if app else None


class CollegePlacementDriveCreateSerializer(serializers.ModelSerializer):
    is_global = serializers.BooleanField(required=False, default=False)

    class Meta:
        model = CollegePlacementDrive
        fields = [
            "college",
            "is_global",
            "company_name",
            "role_title",
            "drive_date",
            "eligible_courses",
            "minimum_readiness_score",
            "package_lpa",
            "status",
            "description",
        ]
        extra_kwargs = {
            "college": {"required": False, "allow_null": True},
        }


class CollegePlacementDriveUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CollegePlacementDrive
        fields = [
            "company_name",
            "role_title",
            "drive_date",
            "eligible_courses",
            "minimum_readiness_score",
            "package_lpa",
            "status",
            "description",
        ]


class DriveApplicationSerializer(serializers.ModelSerializer):
    drive_id = serializers.UUIDField(source="drive.id", read_only=True)
    company_name = serializers.CharField(source="drive.company_name", read_only=True)
    role_title = serializers.CharField(source="drive.role_title", read_only=True)
    drive_date = serializers.DateField(source="drive.drive_date", read_only=True)

    class Meta:
        model = DriveApplication
        fields = [
            "id",
            "drive_id",
            "company_name",
            "role_title",
            "drive_date",
            "status",
            "notes",
            "created_at",
        ]
        read_only_fields = fields


class DriveApplySerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class DriveApplicationStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=DriveApplication.STATUS_CHOICES)
    notes = serializers.CharField(required=False, allow_blank=True)


class TPOProvisionInputSerializer(serializers.Serializer):
    email = serializers.EmailField()
    college_id = serializers.IntegerField(min_value=1)
    verify_email = serializers.BooleanField(required=False, default=False)
