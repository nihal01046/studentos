from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.careers.models import JobRole, Skill
from apps.jobs.models import VerifiedJob


class Command(BaseCommand):
    help = "Seeds genuine verified job listings for entry-level college graduates"

    def handle(self, *args, **options):
        self.stdout.write("Seeding verified entry-level jobs...")

        role_backend = JobRole.objects.filter(slug="backend-developer").first()
        role_frontend = JobRole.objects.filter(slug="frontend-developer").first()
        role_fullstack = JobRole.objects.filter(slug="full-stack-developer").first()
        role_data = JobRole.objects.filter(slug="data-analyst").first()

        py_skill = Skill.objects.filter(slug="python").first()
        dj_skill = Skill.objects.filter(slug="django").first()
        sql_skill = Skill.objects.filter(slug="postgresql").first()
        react_skill = Skill.objects.filter(slug="react").first()
        node_skill = Skill.objects.filter(slug="nodejs").first()

        jobs_data = [
            {
                "title": "Graduate Backend Engineer",
                "company_name": "Razorpay",
                "role": role_backend,
                "location": "Bengaluru, Karnataka",
                "work_mode": "hybrid",
                "salary_min": Decimal("800000.00"),
                "salary_max": Decimal("1400000.00"),
                "source_verified": True,
                "source_url": "https://razorpay.com/jobs",
                "description": "Looking for entry-level engineers with solid fundamentals in Python, distributed systems, and SQL databases. Will work on payment gateway routing services.",
                "skills": [py_skill, dj_skill, sql_skill],
            },
            {
                "title": "Associate Frontend Developer",
                "company_name": "Swiggy",
                "role": role_frontend,
                "location": "Bengaluru, Karnataka",
                "work_mode": "hybrid",
                "salary_min": Decimal("750000.00"),
                "salary_max": Decimal("1200000.00"),
                "source_verified": True,
                "source_url": "https://swiggy.com/careers",
                "description": "Build high-performance, accessible consumer web interfaces using React, Next.js, and TypeScript. Must demonstrate understanding of responsive UI.",
                "skills": [react_skill],
            },
            {
                "title": "Junior Software Engineer",
                "company_name": "Zoho Corporation",
                "role": role_backend,
                "location": "Chennai, Tamil Nadu",
                "work_mode": "onsite",
                "salary_min": Decimal("600000.00"),
                "salary_max": Decimal("900000.00"),
                "source_verified": True,
                "source_url": "https://zoho.com/careers",
                "description": "Entry-level development across SaaS productivity applications. Strong core problem-solving, data structures, and database principles required.",
                "skills": [py_skill, sql_skill],
            },
            {
                "title": "Full Stack Engineer (Campus 2026)",
                "company_name": "Freshworks",
                "role": role_fullstack,
                "location": "Chennai, Tamil Nadu",
                "work_mode": "hybrid",
                "salary_min": Decimal("700000.00"),
                "salary_max": Decimal("1100000.00"),
                "source_verified": True,
                "source_url": "https://freshworks.com/careers",
                "description": "Work across both React frontend components and backend microservices. Collaborative agile environment with structured mentorship.",
                "skills": [react_skill, node_skill, sql_skill],
            },
            {
                "title": "Data Analyst Trainee",
                "company_name": "Jio Platforms",
                "role": role_data,
                "location": "Navi Mumbai, Maharashtra",
                "work_mode": "onsite",
                "salary_min": Decimal("550000.00"),
                "salary_max": Decimal("850000.00"),
                "source_verified": True,
                "source_url": "https://jio.com/careers",
                "description": "Analyze network metrics and subscriber behavior using SQL, Python data frames, and business intelligence dashboards.",
                "skills": [py_skill, sql_skill],
            },
        ]

        count = 0
        for item in jobs_data:
            skills = item.pop("skills", [])
            job, created = VerifiedJob.objects.update_or_create(
                title=item["title"],
                company_name=item["company_name"],
                defaults=item,
            )
            for s in skills:
                if s:
                    job.skills_required.add(s)
            count += 1

        self.stdout.write(self.style.SUCCESS(f"Successfully seeded {count} verified job postings."))
