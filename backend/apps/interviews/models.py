import uuid
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.careers.models import JobRole
from apps.common.models import SoftDeleteModel, TimeStampedModel
from apps.students.models import StudentProfile


class InterviewSession(TimeStampedModel, SoftDeleteModel):
    TYPE_CHOICES = [
        ("technical", "Technical Architecture & Depth"),
        ("dsa", "DSA & Problem Solving"),
        ("system_design", "System Design & Tradeoffs"),
        ("behavioral", "HR & Communication"),
    ]
    STATUS_CHOICES = [
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="interviews",
        db_index=True,
    )
    role = models.ForeignKey(
        JobRole,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interview_sessions",
    )
    title = models.CharField(max_length=150)
    interview_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default="technical", db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_progress", db_index=True)
    overall_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    technical_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    communication_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    rubric_feedback = models.JSONField(default=dict)

    class Meta:
        db_table = "interviews_sessions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["profile", "status"], name="idx_intrv_prof_status"),
        ]

    def __str__(self):
        return f"{self.title} for {self.profile} ({self.status}, {self.overall_score or 'Ongoing'})"


class InterviewMessage(TimeStampedModel):
    ROLE_CHOICES = [
        ("interviewer", "Interviewer"),
        ("candidate", "Candidate"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        InterviewSession,
        on_delete=models.CASCADE,
        related_name="messages",
        db_index=True,
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()

    class Meta:
        db_table = "interviews_messages"
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.role}] in {self.session.title}: {self.content[:40]}..."


class DSAPracticeProblem(TimeStampedModel):
    DIFF_CHOICES = [
        ("easy", "Easy"),
        ("medium", "Medium"),
        ("hard", "Hard"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=150, unique=True)
    difficulty = models.CharField(max_length=20, choices=DIFF_CHOICES, db_index=True)
    topic = models.CharField(max_length=100, db_index=True)
    description = models.TextField()
    starter_code = models.TextField(blank=True)
    test_cases = models.JSONField(default=list)

    class Meta:
        db_table = "interviews_dsa_problems"
        ordering = ["difficulty", "title"]

    def __str__(self):
        return f"[{self.difficulty.upper()}] {self.title} ({self.topic})"


class DSASubmission(TimeStampedModel):
    STATUS_CHOICES = [
        ("passed", "Passed"),
        ("failed", "Failed"),
        ("syntax_error", "Syntax / Compile Error"),
        ("runtime_error", "Runtime Error"),
        ("timeout", "Timeout"),
        ("unavailable", "Judge Unavailable"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="dsa_submissions",
        db_index=True,
    )
    problem = models.ForeignKey(
        DSAPracticeProblem,
        on_delete=models.CASCADE,
        related_name="submissions",
        db_index=True,
    )
    code = models.TextField()
    language = models.CharField(max_length=30, default="python")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="unavailable", db_index=True)
    passed = models.BooleanField(null=True, blank=True, default=None)
    runtime_ms = models.PositiveIntegerField(null=True, blank=True, default=None)
    stdout = models.TextField(blank=True, default="")
    stderr = models.TextField(blank=True, default="")
    test_results = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "interviews_dsa_submissions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["profile", "passed"], name="idx_dsa_prof_passed"),
        ]

    def __str__(self):
        return f"{self.profile} -> {self.problem.title} ({self.status})"


class MentorConversation(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="mentor_chats",
        db_index=True,
    )
    title = models.CharField(max_length=150, default="Career Guidance Session")

    class Meta:
        db_table = "interviews_mentor_conversations"


class MentorMessage(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        MentorConversation,
        on_delete=models.CASCADE,
        related_name="messages",
        db_index=True,
    )
    sender = models.CharField(max_length=20, choices=[("student", "Student"), ("mentor", "AI Mentor")])
    message = models.TextField()
    citations = models.JSONField(default=list, help_text="Citations to verified student gaps and readiness numbers")

    class Meta:
        db_table = "interviews_mentor_messages"
        ordering = ["created_at"]
