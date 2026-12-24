import uuid
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.common.models import SoftDeleteModel, TimeStampedModel
from apps.students.models import StudentProfile


class Resume(TimeStampedModel, SoftDeleteModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="resumes",
        db_index=True,
    )
    title = models.CharField(max_length=150, default="My Professional Resume")
    file = models.FileField(upload_to="resumes/%Y/%m/", null=True, blank=True)
    raw_content = models.TextField(blank=True, help_text="Plain text extracted from uploaded PDF or drafted directly")
    sections = models.JSONField(
        default=dict,
        help_text="Structured sections: contact, summary, education, experience, projects, skills",
    )
    ats_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    ats_feedback = models.JSONField(default=dict)
    is_primary = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "resumes_resumes"
        ordering = ["-is_primary", "-created_at"]
        indexes = [
            models.Index(fields=["profile", "is_primary"], name="idx_resume_prof_primary"),
        ]

    def __str__(self):
        return f"{self.title} for {self.profile} (ATS: {self.ats_score or 'Unanalyzed'})"
