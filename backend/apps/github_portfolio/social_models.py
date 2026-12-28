from django.conf import settings
from django.db import models


class ConsentRecord(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="social_consents",
        db_index=True,
    )
    provider = models.CharField(max_length=20)
    notice_version = models.CharField(max_length=10)
    given_at = models.DateTimeField(auto_now_add=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "social_consent_records"
        ordering = ["-given_at"]
        indexes = [
            models.Index(fields=["user", "provider", "withdrawn_at"], name="idx_consent_user_prov_active"),
        ]

    def __str__(self):
        state = "withdrawn" if self.withdrawn_at else "active"
        return f"ConsentRecord({self.user_id}, {self.provider}, v{self.notice_version}, {state})"


class LinkedProfile(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="linked_profiles",
        db_index=True,
    )
    provider = models.CharField(max_length=20)
    data = models.JSONField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "social_linked_profiles"
        constraints = [
            models.UniqueConstraint(fields=["user", "provider"], name="one_link_per_provider"),
        ]
        indexes = [
            models.Index(fields=["user", "provider"], name="idx_linked_user_prov"),
        ]

    def __str__(self):
        return f"LinkedProfile({self.user_id}, {self.provider})"
