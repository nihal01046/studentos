import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from apps.accounts.managers import UserManager
from apps.common.models import SoftDeleteModel, TimeStampedModel


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel, SoftDeleteModel):
    """
    Primary user model. Email is the login field, no username.
    Follows single-branch discipline: soft-delete, indexed FKs, named constraints.
    """

    ROLE_CHOICES = [
        ("student", "Student"),
        ("mentor", "Mentor"),
        ("tpo", "Training & Placement Officer"),
        ("admin", "Admin"),
    ]

    PLAN_CHOICES = [
        ("free", "Free"),
        ("pro", "Pro"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, max_length=255, db_index=True)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)

    is_active = models.BooleanField(default=True)
    is_email_verified = models.BooleanField(default=False, db_index=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="student")
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default="free")
    is_staff = models.BooleanField(default=False)
    is_demo = models.BooleanField(default=False, db_index=True)

    last_login_at = models.DateTimeField(null=True, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "auth_users"
        indexes = [
            models.Index(fields=["email", "is_active"], name="idx_users_email_active"),
            models.Index(fields=["role"], name="idx_users_role"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(email=models.functions.Lower("email")),
                name="chk_auth_users_email_lower",
            ),
        ]

    def __str__(self):
        return self.email

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.email.strip().lower()

    def anonymize_and_delete(self):
        """
        Anonymizes PII immediately and soft-deletes the user.
        email -> deleted+<id>@invalid
        """
        self.email = f"deleted+{self.id}@invalid"
        self.first_name = ""
        self.last_name = ""
        self.phone_number = None
        self.is_active = False
        self.deleted_at = timezone.now()
        self.save()


class EmailVerificationToken(TimeStampedModel):
    """
    Single-use email verification token stored only as SHA-256 hash.
    Lifetime: 24 hours.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="verification_tokens",
        db_index=True,
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "auth_email_verification_tokens"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(token_hash__regex=r"^[a-f0-9]{64}$"),
                name="chk_verif_token_hash_len",
            ),
        ]

    def __str__(self):
        return f"VerifyToken({self.user.email}, used={self.used_at is not None})"

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and self.expires_at > timezone.now()


class PasswordResetToken(TimeStampedModel):
    """
    Single-use password reset token stored only as SHA-256 hash.
    Lifetime: 1 hour.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="password_reset_tokens",
        db_index=True,
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "auth_password_reset_tokens"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(token_hash__regex=r"^[a-f0-9]{64}$"),
                name="chk_pw_reset_token_hash_len",
            ),
        ]

    def __str__(self):
        return f"PasswordResetToken({self.user.email}, used={self.used_at is not None})"

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and self.expires_at > timezone.now()
