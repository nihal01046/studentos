import uuid
from django.db import models
from django.utils import timezone
from apps.students.models import StudentProfile


class DailyRollup(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="daily_rollups",
    )
    date = models.DateField(db_index=True)
    tasks_completed = models.PositiveIntegerField(default=0)
    tasks_skipped = models.PositiveIntegerField(default=0)
    minutes_studied = models.PositiveIntegerField(default=0)
    dsa_problems_solved = models.PositiveIntegerField(default=0)
    interviews_completed = models.PositiveIntegerField(default=0)
    readiness_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "analytics_daily_rollups"
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "date"],
                condition=models.Q(deleted_at__isnull=True),
                name="uq_student_date_rollup",
            )
        ]
        indexes = [
            models.Index(fields=["student", "date"]),
        ]

    def __str__(self):
        return f"{self.student} - {self.date} (Tasks: {self.tasks_completed}, DSA: {self.dsa_problems_solved})"


class StudentStreak(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="streak_record",
    )
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    total_active_days = models.PositiveIntegerField(default=0)
    last_active_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "analytics_streaks"

    def __str__(self):
        return f"{self.student}: Current {self.current_streak}d / Longest {self.longest_streak}d"
