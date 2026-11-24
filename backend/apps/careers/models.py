import uuid
from decimal import Decimal
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.common.models import SoftDeleteModel, TimeStampedModel
from apps.students.models import StudentProfile


class Skill(TimeStampedModel):
    CATEGORY_CHOICES = [
        ("language", "Language"),
        ("framework", "Framework"),
        ("database", "Database"),
        ("tool", "Tool"),
        ("concept", "Concept"),
        ("soft", "Soft Skill"),
    ]

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True, db_index=True)
    slug = models.SlugField(max_length=100, unique=True, db_index=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, db_index=True)

    class Meta:
        db_table = "careers_skills"
        indexes = [
            models.Index(fields=["category", "name"], name="idx_skills_cat_name"),
        ]

    def __str__(self):
        return f"{self.name} ({self.category})"


class StudentSkill(TimeStampedModel, SoftDeleteModel):
    PROVENANCE_CHOICES = [
        ("self", "Self Reported"),
        ("project", "Project Evidence"),
        ("quiz", "Quiz Verified"),
        ("github", "GitHub Analyzed"),
        ("certificate", "Certificate Verified"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="skills",
        db_index=True,
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="student_skills",
        db_index=True,
    )
    level = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Skill competency level from 0 to 100",
    )
    provenance = models.CharField(
        max_length=20,
        choices=PROVENANCE_CHOICES,
        default="self",
        db_index=True,
    )
    evidence = models.JSONField(default=dict, blank=True)
    last_used_at = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "careers_student_skills"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(level__gte=0) & models.Q(level__lte=100),
                name="chk_student_skill_level_range",
            ),
            models.UniqueConstraint(
                fields=["profile", "skill"],
                condition=models.Q(deleted_at__isnull=True),
                name="uq_profile_skill_active",
            ),
        ]
        indexes = [
            models.Index(fields=["profile", "provenance"], name="idx_std_skill_profile_prov"),
        ]

    def __str__(self):
        return f"{self.skill.name} ({self.level}%) for {self.profile}"


class JobRole(TimeStampedModel):
    FAMILY_CHOICES = [
        ("backend", "Backend"),
        ("frontend", "Frontend"),
        ("fullstack", "Full Stack"),
        ("data", "Data"),
        ("devops", "DevOps / Cloud"),
        ("security", "Security"),
        ("design", "Design"),
        ("mobile", "Mobile"),
    ]

    id = models.BigAutoField(primary_key=True)
    slug = models.SlugField(max_length=100, unique=True, db_index=True)
    title = models.CharField(max_length=100)
    family = models.CharField(max_length=30, choices=FAMILY_CHOICES, db_index=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "careers_job_roles"

    def __str__(self):
        return self.title


class JobRoleSkill(TimeStampedModel):
    id = models.BigAutoField(primary_key=True)
    role = models.ForeignKey(
        JobRole,
        on_delete=models.CASCADE,
        related_name="role_skills",
        db_index=True,
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="role_skills",
        db_index=True,
    )
    required_level = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    weight = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        help_text="Relative requirement weight (e.g. 1.0, 2.0)",
    )
    is_core = models.BooleanField(default=True)

    class Meta:
        db_table = "careers_job_role_skills"
        constraints = [
            models.UniqueConstraint(fields=["role", "skill"], name="uq_role_skill"),
            models.CheckConstraint(
                condition=models.Q(required_level__gte=0) & models.Q(required_level__lte=100),
                name="chk_role_skill_level_range",
            ),
            models.CheckConstraint(
                condition=models.Q(weight__gt=0),
                name="chk_role_skill_weight_positive",
            ),
        ]

    def __str__(self):
        return f"{self.role.title} -> {self.skill.name} (req: {self.required_level}%, w: {self.weight})"


class CareerGoal(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="career_goals",
        db_index=True,
    )
    role = models.ForeignKey(
        JobRole,
        on_delete=models.PROTECT,
        related_name="student_goals",
        db_index=True,
    )
    is_primary = models.BooleanField(default=True, db_index=True)
    target_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "careers_career_goals"
        constraints = [
            models.UniqueConstraint(
                fields=["profile"],
                condition=models.Q(is_primary=True),
                name="uq_profile_primary_goal",
            ),
        ]

    def __str__(self):
        return f"{self.profile} -> {self.role.title} (Primary={self.is_primary})"


class ReadinessSnapshot(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="readiness_snapshots",
        db_index=True,
    )
    snapshot_date = models.DateField(db_index=True)
    score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    components = models.JSONField(default=dict)
    weights_version = models.CharField(max_length=20, default="2026.11.v1")
    confidence = models.CharField(
        max_length=20,
        choices=[
            ("none", "None"),
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
        ],
        default="none",
    )
    drivers = models.JSONField(default=dict)

    class Meta:
        db_table = "careers_readiness_snapshots"
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "snapshot_date"],
                name="uq_snapshot_profile_date",
            ),
            models.CheckConstraint(
                condition=models.Q(score__gte=0) & models.Q(score__lte=100),
                name="chk_readiness_score_range",
            ),
        ]
        indexes = [
            models.Index(fields=["profile", "-snapshot_date"], name="idx_snapshot_prof_date_desc"),
        ]

    def __str__(self):
        return f"{self.profile} on {self.snapshot_date}: {self.score}/100"
