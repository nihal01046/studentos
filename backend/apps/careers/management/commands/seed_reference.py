from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.careers.models import JobRole, JobRoleSkill, Skill

SKILLS_DATA = [
    # Languages (16)
    ("Python", "python", "language"),
    ("JavaScript", "javascript", "language"),
    ("TypeScript", "typescript", "language"),
    ("Java", "java", "language"),
    ("C++", "cpp", "language"),
    ("C", "c", "language"),
    ("C#", "csharp", "language"),
    ("Go", "go", "language"),
    ("Rust", "rust", "language"),
    ("Kotlin", "kotlin", "language"),
    ("Swift", "swift", "language"),
    ("PHP", "php", "language"),
    ("Ruby", "ruby", "language"),
    ("SQL", "sql", "language"),
    ("HTML", "html", "language"),
    ("CSS", "css", "language"),
    # Frameworks (13)
    ("Django", "django", "framework"),
    ("FastAPI", "fastapi", "framework"),
    ("Flask", "flask", "framework"),
    ("React", "react", "framework"),
    ("Next.js", "nextjs", "framework"),
    ("Node.js", "nodejs", "framework"),
    ("Express", "express", "framework"),
    ("Vue.js", "vuejs", "framework"),
    ("Angular", "angular", "framework"),
    ("Spring Boot", "spring-boot", "framework"),
    ("ASP.NET Core", "aspnet-core", "framework"),
    ("Flutter", "flutter", "framework"),
    ("React Native", "react-native", "framework"),
    # Databases (8)
    ("PostgreSQL", "postgresql", "database"),
    ("MySQL", "mysql", "database"),
    ("SQLite", "sqlite", "database"),
    ("MongoDB", "mongodb", "database"),
    ("Redis", "redis", "database"),
    ("Cassandra", "cassandra", "database"),
    ("DynamoDB", "dynamodb", "database"),
    ("Elasticsearch", "elasticsearch", "database"),
    # Tools (13)
    ("Git", "git", "tool"),
    ("GitHub", "github", "tool"),
    ("Docker", "docker", "tool"),
    ("Kubernetes", "kubernetes", "tool"),
    ("Linux", "linux", "tool"),
    ("AWS", "aws", "tool"),
    ("Azure", "azure", "tool"),
    ("GCP", "gcp", "tool"),
    ("Jenkins", "jenkins", "tool"),
    ("Terraform", "terraform", "tool"),
    ("Postman", "postman", "tool"),
    ("Vite", "vite", "tool"),
    ("Webpack", "webpack", "tool"),
    # Concepts (7)
    ("Data Structures & Algorithms", "dsa", "concept"),
    ("Object-Oriented Programming", "oop", "concept"),
    ("Database Design", "database-design", "concept"),
    ("System Design", "system-design", "concept"),
    ("REST APIs", "rest-apis", "concept"),
    ("Microservices", "microservices", "concept"),
    ("Web Security", "web-security", "concept"),
    # Soft Skills (4) -> total 61
    ("Technical Communication", "technical-communication", "soft"),
    ("Problem Solving", "problem-solving", "soft"),
    ("Team Collaboration", "team-collaboration", "soft"),
    ("Time Management", "time-management", "soft"),
]

ROLES_DATA = [
    ("backend-developer", "Backend Developer", "backend", "Builds resilient backend APIs, databases, and microservices."),
    ("java-developer", "Java Developer", "backend", "Specializes in enterprise Java, Spring Boot, and robust architectures."),
    ("dotnet-developer", ".NET Developer", "backend", "Develops enterprise solutions using C#, .NET Core, and Microsoft Azure."),
    ("python-developer", "Python Developer", "backend", "Builds web backends, automation scripts, and data services with Python."),
    ("data-analyst", "Data Analyst", "data", "Transforms raw datasets into business intelligence and statistical reports."),
    ("data-scientist", "Data Scientist", "data", "Applies machine learning, statistical modeling, and algorithms to complex data."),
    ("ui-ux-designer", "UI/UX Designer", "design", "Crafts accessible, human-centered digital user interfaces and interaction flows."),
    ("cloud-engineer", "Cloud Engineer", "devops", "Architects, deploys, and monitors scalable cloud infrastructure."),
    ("devops-engineer", "DevOps Engineer", "devops", "Automates CI/CD pipelines, container orchestration, and infrastructure as code."),
    ("frontend-developer", "Frontend Developer", "frontend", "Builds high-performance, accessible, responsive client web experiences."),
    ("full-stack-developer", "Full Stack Developer", "fullstack", "Master of both client-side and server-side web engineering."),
    ("mobile-developer", "Mobile Developer", "mobile", "Creates cross-platform and native mobile apps for iOS and Android."),
    ("cybersecurity-analyst", "Cybersecurity Analyst", "security", "Defends network systems, web applications, and data against security vulnerabilities."),
]

# (role_slug, skill_slug, required_level, weight, is_core)
ROLE_SKILLS_DATA = [
    # Backend Developer (10)
    ("backend-developer", "python", 75, Decimal("2.0"), True),
    ("backend-developer", "sql", 80, Decimal("2.0"), True),
    ("backend-developer", "postgresql", 75, Decimal("1.5"), True),
    ("backend-developer", "django", 75, Decimal("1.5"), True),
    ("backend-developer", "rest-apis", 85, Decimal("1.5"), True),
    ("backend-developer", "dsa", 70, Decimal("1.0"), True),
    ("backend-developer", "git", 70, Decimal("1.0"), True),
    ("backend-developer", "docker", 60, Decimal("1.0"), False),
    ("backend-developer", "redis", 60, Decimal("1.0"), False),
    ("backend-developer", "system-design", 65, Decimal("1.0"), False),
    # Java Developer (9)
    ("java-developer", "java", 85, Decimal("2.0"), True),
    ("java-developer", "spring-boot", 80, Decimal("2.0"), True),
    ("java-developer", "sql", 75, Decimal("1.5"), True),
    ("java-developer", "mysql", 70, Decimal("1.0"), True),
    ("java-developer", "oop", 85, Decimal("1.5"), True),
    ("java-developer", "dsa", 75, Decimal("1.0"), True),
    ("java-developer", "git", 70, Decimal("1.0"), True),
    ("java-developer", "docker", 60, Decimal("1.0"), False),
    ("java-developer", "rest-apis", 80, Decimal("1.5"), True),
    # .NET Developer (8)
    ("dotnet-developer", "csharp", 85, Decimal("2.0"), True),
    ("dotnet-developer", "aspnet-core", 80, Decimal("2.0"), True),
    ("dotnet-developer", "sql", 75, Decimal("1.5"), True),
    ("dotnet-developer", "azure", 65, Decimal("1.0"), False),
    ("dotnet-developer", "rest-apis", 80, Decimal("1.5"), True),
    ("dotnet-developer", "dsa", 70, Decimal("1.0"), True),
    ("dotnet-developer", "git", 70, Decimal("1.0"), True),
    ("dotnet-developer", "oop", 85, Decimal("1.5"), True),
    # Python Developer (8)
    ("python-developer", "python", 85, Decimal("2.0"), True),
    ("python-developer", "django", 75, Decimal("1.5"), True),
    ("python-developer", "fastapi", 70, Decimal("1.5"), True),
    ("python-developer", "sql", 75, Decimal("1.5"), True),
    ("python-developer", "postgresql", 70, Decimal("1.0"), True),
    ("python-developer", "git", 70, Decimal("1.0"), True),
    ("python-developer", "rest-apis", 80, Decimal("1.5"), True),
    ("python-developer", "dsa", 70, Decimal("1.0"), True),
    # Data Analyst (8)
    ("data-analyst", "sql", 85, Decimal("2.0"), True),
    ("data-analyst", "python", 75, Decimal("2.0"), True),
    ("data-analyst", "postgresql", 70, Decimal("1.5"), True),
    ("data-analyst", "database-design", 70, Decimal("1.5"), True),
    ("data-analyst", "problem-solving", 80, Decimal("1.0"), True),
    ("data-analyst", "technical-communication", 75, Decimal("1.0"), True),
    ("data-analyst", "git", 60, Decimal("1.0"), False),
    ("data-analyst", "sqlite", 65, Decimal("1.0"), False),
    # Data Scientist (9)
    ("data-scientist", "python", 90, Decimal("2.0"), True),
    ("data-scientist", "sql", 80, Decimal("1.5"), True),
    ("data-scientist", "dsa", 75, Decimal("1.5"), True),
    ("data-scientist", "problem-solving", 85, Decimal("1.5"), True),
    ("data-scientist", "git", 70, Decimal("1.0"), True),
    ("data-scientist", "postgresql", 70, Decimal("1.0"), False),
    ("data-scientist", "docker", 60, Decimal("1.0"), False),
    ("data-scientist", "technical-communication", 75, Decimal("1.0"), True),
    ("data-scientist", "database-design", 70, Decimal("1.0"), False),
    # UI/UX Designer (7)
    ("ui-ux-designer", "html", 75, Decimal("1.5"), True),
    ("ui-ux-designer", "css", 85, Decimal("2.0"), True),
    ("ui-ux-designer", "technical-communication", 85, Decimal("1.5"), True),
    ("ui-ux-designer", "team-collaboration", 80, Decimal("1.0"), True),
    ("ui-ux-designer", "problem-solving", 80, Decimal("1.0"), True),
    ("ui-ux-designer", "javascript", 60, Decimal("1.0"), False),
    ("ui-ux-designer", "git", 55, Decimal("1.0"), False),
    # Cloud Engineer (8)
    ("cloud-engineer", "aws", 80, Decimal("2.0"), True),
    ("cloud-engineer", "linux", 80, Decimal("1.5"), True),
    ("cloud-engineer", "docker", 75, Decimal("1.5"), True),
    ("cloud-engineer", "kubernetes", 70, Decimal("1.5"), True),
    ("cloud-engineer", "terraform", 70, Decimal("1.5"), True),
    ("cloud-engineer", "python", 65, Decimal("1.0"), False),
    ("cloud-engineer", "git", 75, Decimal("1.0"), True),
    ("cloud-engineer", "web-security", 70, Decimal("1.0"), True),
    # DevOps Engineer (9)
    ("devops-engineer", "docker", 85, Decimal("2.0"), True),
    ("devops-engineer", "kubernetes", 80, Decimal("2.0"), True),
    ("devops-engineer", "linux", 80, Decimal("1.5"), True),
    ("devops-engineer", "jenkins", 75, Decimal("1.5"), True),
    ("devops-engineer", "terraform", 75, Decimal("1.5"), True),
    ("devops-engineer", "git", 85, Decimal("1.5"), True),
    ("devops-engineer", "aws", 75, Decimal("1.0"), True),
    ("devops-engineer", "python", 70, Decimal("1.0"), False),
    ("devops-engineer", "web-security", 70, Decimal("1.0"), False),
    # Frontend Developer (9)
    ("frontend-developer", "javascript", 85, Decimal("2.0"), True),
    ("frontend-developer", "typescript", 80, Decimal("1.5"), True),
    ("frontend-developer", "react", 85, Decimal("2.0"), True),
    ("frontend-developer", "nextjs", 75, Decimal("1.5"), True),
    ("frontend-developer", "html", 90, Decimal("1.5"), True),
    ("frontend-developer", "css", 85, Decimal("1.5"), True),
    ("frontend-developer", "git", 75, Decimal("1.0"), True),
    ("frontend-developer", "rest-apis", 75, Decimal("1.0"), True),
    ("frontend-developer", "vite", 70, Decimal("1.0"), False),
    # Full Stack Developer (10)
    ("full-stack-developer", "javascript", 85, Decimal("2.0"), True),
    ("full-stack-developer", "typescript", 80, Decimal("1.5"), True),
    ("full-stack-developer", "react", 80, Decimal("1.5"), True),
    ("full-stack-developer", "nodejs", 80, Decimal("1.5"), True),
    ("full-stack-developer", "sql", 75, Decimal("1.5"), True),
    ("full-stack-developer", "postgresql", 75, Decimal("1.0"), True),
    ("full-stack-developer", "rest-apis", 80, Decimal("1.0"), True),
    ("full-stack-developer", "git", 75, Decimal("1.0"), True),
    ("full-stack-developer", "docker", 65, Decimal("1.0"), False),
    ("full-stack-developer", "dsa", 70, Decimal("1.0"), True),
    # Mobile Developer (8)
    ("mobile-developer", "flutter", 80, Decimal("2.0"), True),
    ("mobile-developer", "kotlin", 75, Decimal("1.5"), True),
    ("mobile-developer", "react-native", 70, Decimal("1.5"), False),
    ("mobile-developer", "javascript", 75, Decimal("1.0"), True),
    ("mobile-developer", "rest-apis", 75, Decimal("1.0"), True),
    ("mobile-developer", "git", 75, Decimal("1.0"), True),
    ("mobile-developer", "dsa", 65, Decimal("1.0"), False),
    ("mobile-developer", "oop", 75, Decimal("1.0"), True),
    # Cybersecurity Analyst (8) -> Total 108 rows
    ("cybersecurity-analyst", "web-security", 85, Decimal("2.0"), True),
    ("cybersecurity-analyst", "linux", 80, Decimal("1.5"), True),
    ("cybersecurity-analyst", "python", 75, Decimal("1.5"), True),
    ("cybersecurity-analyst", "sql", 75, Decimal("1.5"), True),
    ("cybersecurity-analyst", "git", 70, Decimal("1.0"), True),
    ("cybersecurity-analyst", "problem-solving", 85, Decimal("1.5"), True),
    ("cybersecurity-analyst", "technical-communication", 75, Decimal("1.0"), True),
    ("cybersecurity-analyst", "docker", 60, Decimal("1.0"), False),
]


class Command(BaseCommand):
    help = "Seeds reference skills, job roles, and role-skill requirement matrix (idempotent, safe for production)"

    def handle(self, *args, **options):
        self.stdout.write("Seeding reference skills...")
        skill_objs = {}
        for name, slug, category in SKILLS_DATA:
            obj, _ = Skill.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "category": category},
            )
            skill_objs[slug] = obj
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(skill_objs)} skills."))

        self.stdout.write("Seeding reference job roles...")
        role_objs = {}
        for slug, title, family, desc in ROLES_DATA:
            obj, _ = JobRole.objects.update_or_create(
                slug=slug,
                defaults={"title": title, "family": family, "description": desc, "is_active": True},
            )
            role_objs[slug] = obj
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(role_objs)} job roles."))

        self.stdout.write("Seeding role-skill requirements matrix...")
        matrix_count = 0
        for role_slug, skill_slug, req_level, weight, is_core in ROLE_SKILLS_DATA:
            role = role_objs.get(role_slug)
            skill = skill_objs.get(skill_slug)
            if role and skill:
                JobRoleSkill.objects.update_or_create(
                    role=role,
                    skill=skill,
                    defaults={
                        "required_level": req_level,
                        "weight": weight,
                        "is_core": is_core,
                    },
                )
                matrix_count += 1
        self.stdout.write(self.style.SUCCESS(f"Seeded {matrix_count} role-skill matrix rows."))
