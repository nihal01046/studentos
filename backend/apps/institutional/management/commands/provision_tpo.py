from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.students.models import ReferenceCollege, StudentProfile


@transaction.atomic
def assign_tpo_role(email: str, college: ReferenceCollege, verify_email: bool = False) -> tuple[User, StudentProfile]:
    """
    Promotes a non-admin user to Training & Placement Officer (tpo)
    and assigns their StudentProfile to the verified ReferenceCollege.
    """
    user = User.objects.filter(email=email.strip().lower(), deleted_at__isnull=True).first()
    if not user:
        raise ValueError(f"Active user with email '{email}' was not found.")
    if user.role == "admin" or user.is_superuser:
        raise ValueError("Administrator accounts cannot be downgraded to TPO via provisioning.")

    profile, _ = StudentProfile.objects.get_or_create(user=user)
    user.role = "tpo"
    update_fields = ["role", "updated_at"]
    if verify_email and not user.is_email_verified:
        user.is_email_verified = True
        user.email_verified_at = timezone.now()
        update_fields.extend(["is_email_verified", "email_verified_at"])
    user.save(update_fields=update_fields)

    profile.college = college
    profile.save(update_fields=["college", "updated_at"])
    return user, profile


class Command(BaseCommand):
    help = "Assign TPO (Training & Placement Officer) role to a user linked to a verified college."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True, help="Registered email address of the officer")
        parser.add_argument("--college", required=True, help="Verified college name (exact or unique match)")
        parser.add_argument("--verify-email", action="store_true", help="Also mark email verified")

    def handle(self, *args, **options):
        college_query = options["college"].strip()
        matches = list(ReferenceCollege.objects.filter(is_verified=True, name__iexact=college_query))
        if not matches:
            matches = list(ReferenceCollege.objects.filter(is_verified=True, name__icontains=college_query))
        if not matches:
            raise CommandError(f"No verified ReferenceCollege matched '{college_query}'. Run seed_colleges first.")
        if len(matches) > 1:
            raise CommandError(
                f"Multiple verified colleges matched '{college_query}': {', '.join(c.name for c in matches[:5])}"
            )

        try:
            user, profile = assign_tpo_role(
                options["email"],
                matches[0],
                verify_email=bool(options.get("verify_email")),
            )
        except ValueError as exc:
            raise CommandError(str(exc))

        self.stdout.write(
            self.style.SUCCESS(
                f"Provisioned TPO '{user.email}' for '{profile.college.name}'."
            )
        )
