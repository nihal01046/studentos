from decimal import Decimal
from rest_framework import serializers
from apps.careers.models import JobRole, Skill
from apps.careers.serializers import SkillSerializer
from apps.jobs.models import JobApplication, VerifiedJob
from apps.students.models import ReferenceCollege


class VerifiedJobListSerializer(serializers.ModelSerializer):
    match_score = serializers.IntegerField(read_only=True, default=0)
    role_title = serializers.CharField(source="role.title", read_only=True, allow_null=True)
    role_slug = serializers.CharField(source="role.slug", read_only=True, allow_null=True)
    college_id = serializers.IntegerField(source="college.id", read_only=True, allow_null=True)
    college_name = serializers.SerializerMethodField()
    is_college_scoped = serializers.SerializerMethodField()
    posted_by_id = serializers.UUIDField(source="posted_by.id", read_only=True, allow_null=True)

    class Meta:
        model = VerifiedJob
        fields = [
            "id",
            "title",
            "company_name",
            "company_logo_url",
            "role_title",
            "role_slug",
            "college_id",
            "college_name",
            "is_college_scoped",
            "posted_by_id",
            "location",
            "work_mode",
            "salary_min",
            "salary_max",
            "currency",
            "source_verified",
            "is_demo",
            "is_active",
            "match_score",
            "created_at",
        ]
        read_only_fields = fields

    def get_college_name(self, obj) -> str | None:
        return obj.college.name if obj.college else None

    def get_is_college_scoped(self, obj) -> bool:
        return obj.college_id is not None


class VerifiedJobDetailSerializer(serializers.ModelSerializer):
    skills_required = SkillSerializer(many=True, read_only=True)
    match_detail = serializers.DictField(read_only=True)
    role_title = serializers.CharField(source="role.title", read_only=True, allow_null=True)
    role_slug = serializers.CharField(source="role.slug", read_only=True, allow_null=True)
    college_id = serializers.IntegerField(source="college.id", read_only=True, allow_null=True)
    college_name = serializers.SerializerMethodField()
    is_college_scoped = serializers.SerializerMethodField()
    posted_by_id = serializers.UUIDField(source="posted_by.id", read_only=True, allow_null=True)

    class Meta:
        model = VerifiedJob
        fields = [
            "id",
            "title",
            "company_name",
            "company_logo_url",
            "role_title",
            "role_slug",
            "college_id",
            "college_name",
            "is_college_scoped",
            "posted_by_id",
            "location",
            "work_mode",
            "salary_min",
            "salary_max",
            "currency",
            "source_verified",
            "is_demo",
            "is_active",
            "source_url",
            "description",
            "skills_required",
            "match_detail",
            "created_at",
        ]
        read_only_fields = fields

    def get_college_name(self, obj) -> str | None:
        return obj.college.name if obj.college else None

    def get_is_college_scoped(self, obj) -> bool:
        return obj.college_id is not None


class VerifiedJobWriteSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=150)
    company_name = serializers.CharField(max_length=150)
    company_logo_url = serializers.URLField(max_length=255, required=False, allow_blank=True, default="")
    role_slug = serializers.SlugField(max_length=100, required=False, allow_blank=True, allow_null=True)
    college_id = serializers.IntegerField(required=False, allow_null=True)
    is_global = serializers.BooleanField(required=False, default=False)
    location = serializers.CharField(max_length=100)
    work_mode = serializers.ChoiceField(choices=VerifiedJob.WORK_MODE_CHOICES, default="hybrid")
    salary_min = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
    )
    salary_max = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
    )
    currency = serializers.CharField(max_length=3, required=False, default="INR")
    source_url = serializers.URLField(max_length=255, required=False, allow_blank=True, default="")
    description = serializers.CharField()
    skills_required_slugs = serializers.ListField(
        child=serializers.SlugField(max_length=100),
        required=False,
        default=list,
    )
    is_active = serializers.BooleanField(required=False, default=True)

    def validate(self, attrs):
        s_min = attrs.get("salary_min", getattr(self.instance, "salary_min", None))
        s_max = attrs.get("salary_max", getattr(self.instance, "salary_max", None))
        if s_min is not None and s_max is not None and s_max < s_min:
            raise serializers.ValidationError({"salary_max": ["Maximum salary must be >= minimum salary."]})

        role_slug = attrs.pop("role_slug", None)
        if role_slug:
            role = JobRole.objects.filter(slug=role_slug, is_active=True).first()
            if not role:
                raise serializers.ValidationError({"role_slug": [f"Unknown job role '{role_slug}'."]})
            attrs["role"] = role
        elif role_slug == "":
            attrs["role"] = None

        skill_slugs = attrs.pop("skills_required_slugs", None)
        if skill_slugs is not None:
            skills = list(Skill.objects.filter(slug__in=skill_slugs))
            found = {s.slug for s in skills}
            missing = [slug for slug in skill_slugs if slug not in found]
            if missing:
                raise serializers.ValidationError(
                    {"skills_required_slugs": [f"Unknown skill slug(s): {', '.join(missing)}"]}
                )
            attrs["skills"] = skills

        college_id = attrs.get("college_id")
        if college_id is not None:
            college = ReferenceCollege.objects.filter(pk=college_id, is_verified=True).first()
            if not college:
                raise serializers.ValidationError({"college_id": ["Verified college not found."]})
            attrs["college_obj"] = college

        return attrs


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
