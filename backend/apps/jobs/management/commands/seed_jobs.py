import os
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from apps.careers.models import JobRole, Skill
from apps.jobs.models import VerifiedJob


class Command(BaseCommand):
    help = "Optionally seeds unmistakably labeled DEMO job records when --demo and SEED_DEMO_DATA=true are set."

    def add_arguments(self, parser):
        parser.add_argument(
            "--demo",
            action="store_true",
            help="Explicitly confirm seeding fictional demo job data (never verified production jobs).",
        )

    def handle(self, *args, **options):
        if not options.get("demo"):
            raise CommandError(
                "Refusing to seed fabricated production jobs. Pass --demo with SEED_DEMO_DATA=true to seed labeled demo records."
            )

        if os.environ.get("SEED_DEMO_DATA", "false").lower() != "true":
            raise CommandError("Refusing demo seed while SEED_DEMO_DATA is not set to 'true'.")

        role_backend = JobRole.objects.filter(slug="backend-developer").first()
        py_skill = Skill.objects.filter(slug="python").first()
        sql_skill = Skill.objects.filter(slug="postgresql").first()

        demo_jobs = [
            {
                "title": "DEMO DATA — NOT A REAL JOB (Sample Backend Role)",
                "company_name": "Example Campus Technologies (Demo)",
                "role": role_backend,
                "location": "Bengaluru (Demo)",
                "work_mode": "hybrid",
                "salary_min": Decimal("600000.00"),
                "salary_max": Decimal("900000.00"),
                "source_verified": False,
                "is_demo": True,
                "source_url": "https://example.com/demo-job",
                "description": "DEMO DATA — NOT A REAL JOB. Fictional development fixture using example.com.",
                "skills": [py_skill, sql_skill],
            },
        ]

        count = 0
        for item in demo_jobs:
            skills = item.pop("skills", [])
            job, _ = VerifiedJob.objects.update_or_create(
                title=item["title"],
                company_name=item["company_name"],
                defaults=item,
            )
            for s in skills:
                if s:
                    job.skills_required.add(s)
            count += 1

        self.stdout.write(self.style.WARNING(f"Seeded {count} labeled DEMO job record(s)."))
