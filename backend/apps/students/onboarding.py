from django.utils import timezone
from rest_framework.exceptions import ValidationError

ONBOARDING_STEPS = [
    {
        "number": 1,
        "key": "personal",
        "title": "Personal Information",
        "required": True,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 2,
        "key": "education",
        "title": "Education",
        "required": True,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 3,
        "key": "skills",
        "title": "Current Skills",
        "required": True,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 4,
        "key": "interests",
        "title": "Career Interests",
        "required": True,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 5,
        "key": "target_role",
        "title": "Target Job Role",
        "required": True,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 6,
        "key": "salary",
        "title": "Target Salary Range",
        "required": False,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 7,
        "key": "location",
        "title": "Preferred Work Location",
        "required": False,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 8,
        "key": "study_time",
        "title": "Available Study Time",
        "required": False,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 9,
        "key": "projects",
        "title": "Existing Projects",
        "required": False,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 10,
        "key": "experience",
        "title": "Internships and Certifications",
        "required": False,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 11,
        "key": "github",
        "title": "GitHub Profile",
        "required": False,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 12,
        "key": "linkedin",
        "title": "LinkedIn Profile",
        "required": False,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 13,
        "key": "resume",
        "title": "Resume Builder & ATS",
        "required": False,
        "deferred": False,
        "deferred_note": "Resume Builder & ATS Audit is live at /resume — you can upload/draft a resume anytime or skip for now.",
    },
    {
        "number": 14,
        "key": "academics",
        "title": "Academic Information",
        "required": False,
        "deferred": False,
        "deferred_note": None,
    },
    {
        "number": 15,
        "key": "roadmap",
        "title": "First Career Roadmap",
        "required": False,
        "deferred": False,
        "deferred_note": "Career Roadmap is live at /roadmap and builds automatically from your Skills & Target Role.",
    },
]

STEP_MAP = {step["number"]: step for step in ONBOARDING_STEPS}
KEY_MAP = {step["key"]: step for step in ONBOARDING_STEPS}


def is_step_complete(profile, step_meta):
    key = step_meta["key"]
    draft = profile.onboarding_data.get(key)
    if draft is not None:
        return True

    # Check committed model fields if draft isn't explicitly set
    if key == "personal":
        return bool(profile.user.first_name and (profile.state or profile.city))
    elif key == "education":
        return bool((profile.college or profile.college_name_override) and profile.course)
    elif key == "target_role":
        return bool(profile.target_job_role_title)
    elif key == "salary":
        return profile.target_salary_min is not None or profile.target_salary_max is not None
    elif key == "study_time":
        return profile.daily_study_minutes is not None
    elif key == "github":
        return bool(profile.github_username)
    elif key == "linkedin":
        return bool(profile.linkedin_url)
    elif step_meta["deferred"]:
        return False

    return False


def get_onboarding_summary(profile):
    completed_steps = []
    missing_required = []
    step_details = []

    for step in ONBOARDING_STEPS:
        complete = is_step_complete(profile, step)
        if complete:
            completed_steps.append(step["number"])
        elif step["required"]:
            missing_required.append(step["number"])

        step_details.append(
            {
                "number": step["number"],
                "key": step["key"],
                "title": step["title"],
                "required": step["required"],
                "deferred": step["deferred"],
                "deferred_note": step["deferred_note"],
                "is_complete": complete,
            }
        )

    return {
        "current_step": profile.onboarding_step,
        "total_steps": 15,
        "completed_steps": completed_steps,
        "missing_required": missing_required,
        "is_completed": profile.onboarding_completed,
        "completed_at": profile.onboarding_completed_at,
        "onboarding_data": profile.onboarding_data or {},
        "steps": step_details,
    }


def save_step_data(profile, step_number, data):
    step_meta = STEP_MAP.get(step_number)
    if not step_meta:
        raise ValidationError({"step": [f"Invalid step number: {step_number}. Must be between 1 and 15."]})

    key = step_meta["key"]

    # Validate required fields per step
    if step_meta["required"]:
        if not data:
            raise ValidationError({key: ["This required step cannot be empty."]})

        if key == "personal":
            errors = {}
            if not data.get("first_name"):
                errors["first_name"] = ["First name is required."]
            if not data.get("state") and not data.get("city"):
                errors["location"] = ["State or city is required."]
            if errors:
                raise ValidationError(errors)

        elif key == "education":
            errors = {}
            if not data.get("college_name") and not data.get("college_id"):
                errors["college"] = ["College is required."]
            if not data.get("course"):
                errors["course"] = ["Course is required."]
            if not data.get("current_year"):
                errors["current_year"] = ["Current academic year is required."]
            if errors:
                raise ValidationError(errors)

        elif key == "skills":
            skills = data.get("skills")
            if not skills or not isinstance(skills, list) or len(skills) == 0:
                raise ValidationError({"skills": ["At least one skill must be provided."]})

        elif key == "interests":
            interests = data.get("interests")
            if not interests or not isinstance(interests, list) or len(interests) == 0:
                raise ValidationError({"interests": ["At least one career interest must be selected."]})

        elif key == "target_role":
            if not data.get("target_role"):
                raise ValidationError({"target_role": ["Target job role is required."]})

    # Store draft payload
    if not isinstance(profile.onboarding_data, dict):
        profile.onboarding_data = {}
    profile.onboarding_data[key] = data

    # Sync committed model values
    user = profile.user
    user_updated = False

    if key == "personal":
        if "first_name" in data:
            user.first_name = data["first_name"]
            user_updated = True
        if "last_name" in data:
            user.last_name = data["last_name"]
            user_updated = True
        if "state" in data:
            profile.state = data["state"]
        if "city" in data:
            profile.city = data["city"]

    elif key == "education":
        if "college_id" in data and data["college_id"]:
            profile.college_id = data["college_id"]
        elif "college_name" in data:
            profile.college_name_override = data["college_name"]
        if "course" in data:
            profile.course = data["course"]
        if "branch" in data:
            profile.branch = data.get("branch", "")
        if "current_year" in data:
            profile.current_year = data["current_year"]
        if "graduation_year" in data:
            profile.graduation_year = data["graduation_year"]

    elif key == "skills":
        from django.utils.text import slugify
        from django.db.models import Q
        from apps.careers.models import Skill, StudentSkill

        skills_payload = data.get("skills", [])
        if isinstance(skills_payload, list):
            for item in skills_payload:
                if isinstance(item, dict):
                    raw_name = str(item.get("name") or item.get("slug") or "").strip()
                    level_val = item.get("level", 60)
                    provenance = str(item.get("provenance") or "self")
                else:
                    raw_name = str(item or "").strip()
                    level_val = 60
                    provenance = "self"

                if not raw_name:
                    continue
                try:
                    level_int = max(0, min(100, int(level_val)))
                except (TypeError, ValueError):
                    level_int = 60
                if provenance not in ("self", "project", "quiz", "github", "certificate"):
                    provenance = "self"

                slug_candidate = slugify(raw_name)
                skill_obj = Skill.objects.filter(
                    Q(slug__iexact=slug_candidate) | Q(name__iexact=raw_name)
                ).first()
                if not skill_obj and slug_candidate:
                    skill_obj, _ = Skill.objects.get_or_create(
                        slug=slug_candidate,
                        defaults={"name": raw_name[:100], "category": "concept"},
                    )
                if skill_obj:
                    StudentSkill.objects.update_or_create(
                        profile=profile,
                        skill=skill_obj,
                        deleted_at__isnull=True,
                        defaults={
                            "level": level_int,
                            "provenance": provenance,
                        },
                    )

    elif key == "target_role":
        from django.utils.text import slugify
        from django.db.models import Q
        from apps.careers.models import CareerGoal, JobRole

        raw_role = str(data.get("target_role") or "").strip()
        if raw_role:
            role_obj = JobRole.objects.filter(
                Q(slug__iexact=raw_role) | Q(slug__iexact=slugify(raw_role)) | Q(title__iexact=raw_role),
                is_active=True,
            ).first()
            if not role_obj and not JobRole.objects.exists():
                role_obj, _ = JobRole.objects.get_or_create(
                    slug=slugify(raw_role) or "target-role",
                    defaults={"title": raw_role[:100], "family": "backend"},
                )
            if role_obj:
                profile.target_job_role_title = role_obj.title
                CareerGoal.objects.update_or_create(
                    profile=profile,
                    is_primary=True,
                    defaults={"role": role_obj},
                )
            else:
                profile.target_job_role_title = raw_role

    elif key == "salary":
        if "min_salary" in data:
            profile.target_salary_min = data["min_salary"]
        if "max_salary" in data:
            profile.target_salary_max = data["max_salary"]
        if "currency" in data:
            profile.currency = data["currency"]

    elif key == "location":
        if "work_mode" in data:
            profile.preferred_work_mode = data["work_mode"]
        if "locations" in data:
            profile.preferred_locations = data["locations"]

    elif key == "study_time":
        if "daily_study_minutes" in data:
            profile.daily_study_minutes = data["daily_study_minutes"]

    elif key == "github":
        if "github_username" in data:
            profile.github_username = data["github_username"]

    elif key == "linkedin":
        if "linkedin_url" in data:
            profile.linkedin_url = data["linkedin_url"]

    # Advance current step pointer
    if step_number >= profile.onboarding_step and step_number < 15:
        profile.onboarding_step = step_number + 1

    if user_updated:
        user.save(update_fields=["first_name", "last_name"])

    profile.save()
    return get_onboarding_summary(profile)


def complete_onboarding(profile):
    """
    Finalizes the onboarding process.
    Refuses if any required step is missing, returning exact missing step numbers and titles.
    """
    summary = get_onboarding_summary(profile)
    missing = summary["missing_required"]

    if missing:
        missing_titles = [STEP_MAP[num]["title"] for num in missing]
        raise ValidationError(
            {
                "missing_steps": missing,
                "missing_titles": missing_titles,
                "detail": f"Cannot complete onboarding. The following required steps are incomplete: {', '.join(missing_titles)}.",
            }
        )

    profile.onboarding_completed = True
    profile.onboarding_completed_at = timezone.now()
    profile.save(update_fields=["onboarding_completed", "onboarding_completed_at"])

    return get_onboarding_summary(profile)
