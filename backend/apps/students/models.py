import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import SoftDeleteModel, TimeStampedModel


class ReferenceCollege(TimeStampedModel):
    name = models.CharField(max_length=255, db_index=True)
    state = models.CharField(max_length=100, db_index=True)
    city = models.CharField(max_length=100)
    is_verified = models.BooleanField(default=True)

    class Meta:
        db_table = "ref_colleges"
        indexes = [
            models.Index(fields=["name"], name="idx_ref_colleges_name"),
            models.Index(fields=["state"], name="idx_ref_colleges_state"),
        ]

    def __str__(self):
        return f"{self.name} ({self.city}, {self.state})"


class StudentProfile(TimeStampedModel, SoftDeleteModel):
    """
    Primary student career profile.
    One per user. Stores current academic info, career preferences,
    and 15-step resumable onboarding state.
    """

    WORK_MODE_CHOICES = [
        ("remote", "Remote"),
        ("onsite", "Onsite"),
        ("hybrid", "Hybrid"),
        ("any", "Any"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    college = models.ForeignKey(
        ReferenceCollege,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="students",
    )
    college_name_override = models.CharField(max_length=255, blank=True)
    course = models.CharField(max_length=100, blank=True)
    branch = models.CharField(max_length=100, blank=True)
    current_year = models.PositiveSmallIntegerField(null=True, blank=True)
    current_semester = models.PositiveSmallIntegerField(null=True, blank=True)
    graduation_year = models.PositiveSmallIntegerField(null=True, blank=True)

    state = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    timezone = models.CharField(max_length=50, default="Asia/Kolkata")

    target_job_role_title = models.CharField(max_length=100, blank=True)
    target_salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    target_salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    currency = models.CharField(max_length=3, default="INR")

    preferred_work_mode = models.CharField(
        max_length=20,
        choices=WORK_MODE_CHOICES,
        default="any",
    )
    preferred_locations = models.JSONField(default=list, blank=True)
    daily_study_minutes = models.PositiveSmallIntegerField(default=60)

    github_username = models.CharField(max_length=100, blank=True)
    linkedin_url = models.URLField(max_length=255, blank=True)

    # 15-step resumable onboarding state
    onboarding_step = models.PositiveSmallIntegerField(default=1)
    onboarding_completed = models.BooleanField(default=False, db_index=True)
    onboarding_completed_at = models.DateTimeField(null=True, blank=True)
    onboarding_data = models.JSONField(default=dict, blank=True)

    # Settings
    privacy_settings = models.JSONField(default=dict, blank=True)
    notification_settings = models.JSONField(default=dict, blank=True)
    locale = models.CharField(max_length=10, default="en-IN")

    class Meta:
        db_table = "student_profiles"
        indexes = [
            models.Index(fields=["user", "onboarding_completed"], name="idx_profile_onboarding"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(target_salary_max__isnull=True)
                | models.Q(target_salary_min__isnull=True)
                | models.Q(target_salary_max__gte=models.F("target_salary_min")),
                name="chk_profile_salary_range",
            ),
            models.CheckConstraint(
                condition=models.Q(daily_study_minutes__gte=15) & models.Q(daily_study_minutes__lte=720),
                name="chk_profile_study_minutes",
            ),
        ]

    def __str__(self):
        return f"StudentProfile({self.user.email})"


class Education(TimeStampedModel, SoftDeleteModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="educations",
        db_index=True,
    )
    institution_name = models.CharField(max_length=255)
    degree = models.CharField(max_length=100)
    field_of_study = models.CharField(max_length=100)
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    grade_cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    is_current = models.BooleanField(default=True)

    class Meta:
        db_table = "student_educations"
        indexes = [
            models.Index(fields=["profile", "is_current"], name="idx_edu_profile_current"),
        ]

    def __str__(self):
        return f"{self.degree} at {self.institution_name}"
