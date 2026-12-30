import uuid
from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.careers.models import JobRole, Skill
from apps.common.models import SoftDeleteModel, TimeStampedModel
from apps.students.models import ReferenceCollege, StudentProfile


class VerifiedJob(TimeStampedModel, SoftDeleteModel):
    WORK_MODE_CHOICES = [
        ("remote", "Remote"),
        ("onsite", "Onsite"),
        ("hybrid", "Hybrid"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=150)
    company_name = models.CharField(max_length=150)
    company_logo_url = models.URLField(max_length=255, blank=True)
    role = models.ForeignKey(
        JobRole,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
        db_index=True,
    )
    college = models.ForeignKey(
        ReferenceCollege,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
        db_index=True,
        help_text="Scoped to a college when posted by a TPO; null for global platform postings.",
    )
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posted_jobs",
        db_index=True,
    )
    location = models.CharField(max_length=100)
    work_mode = models.CharField(max_length=20, choices=WORK_MODE_CHOICES, default="hybrid")
    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Annual CTC INR",
    )
    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Annual CTC INR",
    )
    currency = models.CharField(max_length=3, default="INR")
    source_verified = models.BooleanField(
        default=True,
        help_text="Strictly verified job posting from direct verified employers",
    )
    is_demo = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Must be False for verified production jobs; True only for explicit dev demo data",
    )
    source_url = models.URLField(max_length=255, blank=True)
    description = models.TextField()
    skills_required = models.ManyToManyField(Skill, related_name="jobs", blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "jobs_verified_jobs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_active", "role"], name="idx_jobs_active_role"),
            models.Index(fields=["location", "work_mode"], name="idx_jobs_loc_mode"),
            models.Index(fields=["college", "is_active"], name="idx_jobs_college_active"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(salary_max__isnull=True)
                | models.Q(salary_min__isnull=True)
                | models.Q(salary_max__gte=models.F("salary_min")),
                name="chk_verified_job_salary_range",
            ),
        ]

    def __str__(self):
        return f"{self.title} at {self.company_name} ({self.location})"


class JobApplication(TimeStampedModel, SoftDeleteModel):
    STATUS_CHOICES = [
        ("saved", "Saved"),
        ("applied", "Applied"),
        ("screening", "Screening"),
        ("interviewing", "Interviewing"),
        ("offered", "Offered"),
        ("rejected", "Rejected"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="job_applications",
        db_index=True,
    )
    job = models.ForeignKey(
        VerifiedJob,
        on_delete=models.CASCADE,
        related_name="applications",
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="saved",
        db_index=True,
    )
    applied_date = models.DateField(null=True, blank=True)
    match_score = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "jobs_applications"
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "job"],
                condition=models.Q(deleted_at__isnull=True),
                name="uq_profile_job_active",
            )
        ]
        indexes = [
            models.Index(fields=["profile", "status"], name="idx_app_prof_status"),
        ]

    def __str__(self):
        return f"{self.profile} -> {self.job.title} ({self.status}, {self.match_score}%)"
