import uuid
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.careers.models import JobRole, Skill
from apps.common.models import SoftDeleteModel, TimeStampedModel
from apps.students.models import StudentProfile


class Roadmap(TimeStampedModel, SoftDeleteModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="roadmaps",
        db_index=True,
    )
    role = models.ForeignKey(
        JobRole,
        on_delete=models.PROTECT,
        related_name="roadmaps",
        db_index=True,
    )
    title = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True, db_index=True)
    target_completion_date = models.DateField(null=True, blank=True)
    total_estimated_hours = models.DecimalField(
        max_digits=6,
        decimal_places=1,
        default=0.0,
    )

    class Meta:
        db_table = "roadmap_roadmaps"
        indexes = [
            models.Index(fields=["profile", "is_active"], name="idx_roadmap_prof_active"),
        ]

    def __str__(self):
        return f"Roadmap: {self.title} for {self.profile}"


class RoadmapMilestone(TimeStampedModel):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    roadmap = models.ForeignKey(
        Roadmap,
        on_delete=models.CASCADE,
        related_name="milestones",
        db_index=True,
    )
    title = models.CharField(max_length=200)
    skill = models.ForeignKey(
        Skill,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="roadmap_milestones",
    )
    order = models.PositiveSmallIntegerField(default=1)
    target_month = models.PositiveSmallIntegerField(default=1)
    target_level = models.PositiveSmallIntegerField(
        default=75,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        db_index=True,
    )

    class Meta:
        db_table = "roadmap_milestones"
        ordering = ["order", "target_month"]
        indexes = [
            models.Index(fields=["roadmap", "order"], name="idx_milestone_rdmp_order"),
        ]

    def __str__(self):
        return f"Month {self.target_month}: {self.title} ({self.status})"


class RoadmapTask(TimeStampedModel):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("skipped", "Skipped"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    milestone = models.ForeignKey(
        RoadmapMilestone,
        on_delete=models.CASCADE,
        related_name="tasks",
        db_index=True,
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    estimated_minutes = models.PositiveSmallIntegerField(
        default=60,
        validators=[MinValueValidator(15), MaxValueValidator(480)],
        help_text="Task duration sized to student study time",
    )
    skill_slug = models.CharField(max_length=100, blank=True)
    order = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        db_index=True,
    )
    scheduled_date = models.DateField(null=True, blank=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "roadmap_tasks"
        ordering = ["milestone__order", "order"]
        indexes = [
            models.Index(fields=["milestone", "status"], name="idx_task_milestone_status"),
            models.Index(fields=["scheduled_date", "status"], name="idx_task_date_status"),
        ]

    def __str__(self):
        return f"{self.title} ({self.estimated_minutes}m, {self.status})"


class TaskEvent(TimeStampedModel):
    EVENT_CHOICES = [
        ("start", "Start"),
        ("complete", "Complete"),
        ("skip", "Skip"),
        ("reschedule", "Reschedule"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(
        RoadmapTask,
        on_delete=models.CASCADE,
        related_name="events",
        db_index=True,
    )
    event_type = models.CharField(max_length=20, choices=EVENT_CHOICES, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "roadmap_task_events"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.task.title} -> {self.event_type} at {self.created_at}"
