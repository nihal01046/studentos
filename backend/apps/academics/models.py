import uuid
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.common.models import SoftDeleteModel, TimeStampedModel
from apps.students.models import StudentProfile


class Subject(TimeStampedModel, SoftDeleteModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="subjects",
        db_index=True,
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50, blank=True)
    semester = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(12)],
    )
    credits = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    color = models.CharField(max_length=20, default="#3b82f6")

    class Meta:
        db_table = "academics_subjects"
        ordering = ["semester", "name"]
        indexes = [
            models.Index(fields=["profile", "semester"], name="idx_subj_prof_sem"),
        ]

    def __str__(self):
        return f"{self.name} ({self.code or f'Sem {self.semester}'})"


class SubjectUnit(TimeStampedModel):
    STATUS_CHOICES = [
        ("not_started", "Not Started"),
        ("in_progress", "In Progress"),
        ("revised", "Revised"),
        ("mastered", "Mastered"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="units",
        db_index=True,
    )
    title = models.CharField(max_length=150)
    order = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="not_started",
        db_index=True,
    )

    class Meta:
        db_table = "academics_subject_units"
        ordering = ["order"]

    def __str__(self):
        return f"{self.subject.name} - {self.title}"


class Assignment(TimeStampedModel, SoftDeleteModel):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("submitted", "Submitted"),
        ("graded", "Graded"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="assignments",
        db_index=True,
    )
    title = models.CharField(max_length=200)
    due_date = models.DateField(db_index=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        db_index=True,
    )
    max_marks = models.PositiveSmallIntegerField(null=True, blank=True)
    marks_obtained = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "academics_assignments"
        ordering = ["due_date"]
        indexes = [
            models.Index(fields=["due_date", "status"], name="idx_asgn_date_status"),
        ]

    def __str__(self):
        return f"{self.title} ({self.subject.name}) due {self.due_date}"


class Exam(TimeStampedModel, SoftDeleteModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="exams",
        db_index=True,
    )
    title = models.CharField(max_length=150)
    exam_date = models.DateField(db_index=True)
    exam_time = models.TimeField(null=True, blank=True)
    weight_percentage = models.PositiveSmallIntegerField(
        default=25,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    target_marks = models.PositiveSmallIntegerField(
        default=80,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    marks_obtained = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    class Meta:
        db_table = "academics_exams"
        ordering = ["exam_date"]

    def __str__(self):
        return f"{self.title} - {self.subject.name} on {self.exam_date}"
