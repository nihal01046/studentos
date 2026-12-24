import uuid
from django.db import models
from django.utils import timezone
from apps.students.models import ReferenceCollege, StudentProfile


class CollegePlacementDrive(models.Model):
    STATUS_CHOICES = [
        ("upcoming", "Upcoming"),
        ("active", "Active"),
        ("completed", "Completed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    college = models.ForeignKey(
        ReferenceCollege,
        on_delete=models.CASCADE,
        related_name="placement_drives",
        null=True,
        blank=True,
    )
    is_global = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Explicitly open across all colleges (admin-managed)",
    )
    company_name = models.CharField(max_length=200)
    role_title = models.CharField(max_length=200)
    drive_date = models.DateField(db_index=True)
    eligible_courses = models.JSONField(default=list)
    minimum_readiness_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=50.00,
    )
    package_lpa = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Annual CTC in INR Lakhs",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="upcoming", db_index=True)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "institutional_placement_drives"
        ordering = ["drive_date", "company_name"]
        indexes = [
            models.Index(fields=["college", "status"]),
            models.Index(fields=["is_global", "status"], name="idx_drive_global_status"),
            models.Index(fields=["drive_date"]),
        ]

    def __str__(self):
        return f"{self.company_name} - {self.role_title} ({self.drive_date})"


class DriveApplication(models.Model):
    STATUS_CHOICES = [
        ("applied", "Applied"),
        ("shortlisted", "Shortlisted"),
        ("selected", "Selected"),
        ("rejected", "Rejected"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    drive = models.ForeignKey(
        CollegePlacementDrive,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="drive_applications",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="applied", db_index=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "institutional_drive_applications"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["drive", "student"],
                condition=models.Q(deleted_at__isnull=True),
                name="uq_drive_student_app",
            )
        ]
        indexes = [
            models.Index(fields=["drive", "status"]),
            models.Index(fields=["student"]),
        ]

    def __str__(self):
        return f"{self.student} -> {self.drive} ({self.status})"
