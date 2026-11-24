"""
StudentOS Careers Database Selectors
Pure queries that bridge Django ORM and pure scoring engines (apps.scoring).
"""

from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from django.utils import timezone
from apps.careers.models import (
    CareerGoal,
    JobRole,
    JobRoleSkill,
    ReadinessSnapshot,
    Skill,
    StudentSkill,
)
from apps.scoring.gaps import (
    SkillRequirement,
    StudentSkillInput,
    analyze_gaps,
)
from apps.scoring.readiness import ComponentInput, compute_readiness
from apps.students.models import StudentProfile


def get_student_skills(profile: StudentProfile) -> List[StudentSkill]:
    """Retrieves all active skills for a student."""
    return list(
        StudentSkill.objects.filter(profile=profile, deleted_at__isnull=True)
        .select_related("skill")
        .order_by("skill__category", "skill__name")
    )


def get_student_skill_inputs(profile: StudentProfile) -> List[StudentSkillInput]:
    """Converts student's active skills into engine input dataclasses."""
    skills = get_student_skills(profile)
    return [
        StudentSkillInput(
            slug=s.skill.slug,
            name=s.skill.name,
            level=s.level,
            provenance=s.provenance,
        )
        for s in skills
    ]


def get_primary_goal(profile: StudentProfile) -> Optional[CareerGoal]:
    """Retrieves the student's primary career goal."""
    return (
        CareerGoal.objects.filter(profile=profile, is_primary=True)
        .select_related("role")
        .first()
    )


def get_role_requirements(role: JobRole) -> List[SkillRequirement]:
    """Retrieves skill requirements for a role as engine input dataclasses."""
    reqs = (
        JobRoleSkill.objects.filter(role=role)
        .select_related("skill")
        .order_by("-weight", "-required_level")
    )
    return [
        SkillRequirement(
            slug=r.skill.slug,
            name=r.skill.name,
            required_level=r.required_level,
            weight=float(r.weight),
            is_core=r.is_core,
        )
        for r in reqs
    ]


def get_gap_analysis_for_profile(
    profile: StudentProfile, role_slug: Optional[str] = None
) -> Tuple[Optional[JobRole], dict]:
    """
    Computes gap analysis for a profile against a given role or their primary career goal.
    Returns (JobRole, gap_dict).
    """
    role = None
    if role_slug:
        role = JobRole.objects.filter(slug=role_slug, is_active=True).first()
    
    if not role:
        goal = get_primary_goal(profile)
        if goal:
            role = goal.role
        elif getattr(profile, "target_job_role_title", None):
            role = JobRole.objects.filter(
                title__iexact=profile.target_job_role_title, is_active=True
            ).first()

    if not role:
        # Default or unassigned: return empty analysis with 0 match
        return None, {
            "role": None,
            "match_score": 0.0,
            "match_percentage": 0.0,
            "gaps": [],
            "summary": {
                "total_requirements": 0,
                "critical": 0,
                "high": 0,
                "actionable_gaps": 0,
                "met": 0,
            },
            "top_actions": [],
        }

    requirements = get_role_requirements(role)
    student_skills = get_student_skill_inputs(profile)
    analysis = analyze_gaps(requirements, student_skills)
    analysis["match_score"] = analysis.get("match_percentage", 0.0)
    analysis["role"] = {
        "slug": role.slug,
        "title": role.title,
        "family": role.family,
    }
    return role, analysis


def get_readiness_for_profile(profile: StudentProfile) -> dict:
    """
    Computes real-time readiness breakdown using pure compute_readiness engine.
    Respects the honesty rule: unmeasured components score 50 (neutral prior).
    """
    role, gap_result = get_gap_analysis_for_profile(profile)
    student_skills = get_student_skills(profile)

    component_inputs = []

    # 1. technical_skills (weight 25)
    if student_skills and role:
        # If target role exists, role match score is our technical skills score
        tech_score = float(gap_result["match_score"])
        component_inputs.append(
            ComponentInput(
                key="technical_skills",
                has_data=True,
                score=tech_score,
                detail={
                    "target_role": role.title,
                    "skills_declared": len(student_skills),
                    "actionable_gaps": gap_result["summary"]["actionable_gaps"],
                },
            )
        )
    elif student_skills:
        # Skills declared but no target role set
        avg_level = sum(s.level for s in student_skills) / len(student_skills)
        component_inputs.append(
            ComponentInput(
                key="technical_skills",
                has_data=True,
                score=float(avg_level),
                detail={
                    "target_role": "None selected",
                    "skills_declared": len(student_skills),
                    "actionable_gaps": 0,
                },
            )
        )
    else:
        component_inputs.append(
            ComponentInput(
                key="technical_skills",
                has_data=False,
                detail={"reason": "No skills added yet."},
            )
        )

    # 2. projects (weight 15) - from onboarding data or future portfolio
    onboarding_data = profile.onboarding_data or {}
    projects_data = onboarding_data.get("projects", [])
    if projects_data and isinstance(projects_data, list) and len(projects_data) > 0:
        # Each substantial project contributes to project score (e.g., 2 projects ~ 60, 3 ~ 80, 4+ ~ 90)
        proj_score = min(100.0, len(projects_data) * 25.0)
        component_inputs.append(
            ComponentInput(
                key="projects",
                has_data=True,
                score=proj_score,
                detail={"project_count": len(projects_data)},
            )
        )
    else:
        component_inputs.append(
            ComponentInput(
                key="projects",
                has_data=False,
                detail={"reason": "No projects listed yet. Arrives with Phase 8 / Portfolio."},
            )
        )

    # 3. dsa (weight 10) - Phase 7
    dsa_count = profile.dsa_submissions.filter(passed=True).values("problem").distinct().count()
    if dsa_count > 0:
        dsa_score = min(100.0, 45.0 + dsa_count * 15.0)
        component_inputs.append(
            ComponentInput(
                key="dsa",
                has_data=True,
                score=dsa_score,
                detail={"problems_solved": dsa_count},
            )
        )
    else:
        component_inputs.append(
            ComponentInput(
                key="dsa",
                has_data=False,
                detail={"reason": "No coding problem practice recorded yet."},
            )
        )

    # 4. resume (weight 10) - Phase 5
    primary_resume = (
        profile.resumes.filter(deleted_at__isnull=True, is_primary=True).first()
        or profile.resumes.filter(deleted_at__isnull=True).first()
    )
    if primary_resume and primary_resume.ats_score is not None:
        component_inputs.append(
            ComponentInput(
                key="resume",
                has_data=True,
                score=float(primary_resume.ats_score),
                detail={
                    "title": primary_resume.title,
                    "ats_score": primary_resume.ats_score,
                },
            )
        )
    else:
        component_inputs.append(
            ComponentInput(
                key="resume",
                has_data=False,
                detail={"reason": "No résumé created or analyzed yet."},
            )
        )

    # 5. github (weight 10) - Phase 8 Portfolio Engine
    gh_profile = getattr(profile, "github_profile", None)
    if gh_profile and gh_profile.deleted_at is None and gh_profile.last_synced_at is not None:
        component_inputs.append(
            ComponentInput(
                key="github",
                has_data=True,
                score=float(gh_profile.overall_relevance_score),
                detail={
                    "username": gh_profile.username,
                    "synced": True,
                    "public_repos": gh_profile.public_repos_count,
                    "total_stars": gh_profile.total_stars_count,
                    "relevance_score": float(gh_profile.overall_relevance_score),
                },
            )
        )
    elif profile.github_username:
        component_inputs.append(
            ComponentInput(
                key="github",
                has_data=True,
                score=60.0,
                detail={"username": profile.github_username, "synced": False},
            )
        )
    else:
        component_inputs.append(
            ComponentInput(
                key="github",
                has_data=False,
                detail={"reason": "GitHub portfolio not connected or synced yet."},
            )
        )

    # 6. interview (weight 10) - Phase 7
    latest_intrv = profile.interviews.filter(status="completed", technical_score__isnull=False).order_by("-created_at").first()
    if latest_intrv and latest_intrv.technical_score is not None:
        component_inputs.append(
            ComponentInput(
                key="interview",
                has_data=True,
                score=float(latest_intrv.technical_score),
                detail={"session_title": latest_intrv.title, "technical_score": latest_intrv.technical_score},
            )
        )
    else:
        component_inputs.append(
            ComponentInput(
                key="interview",
                has_data=False,
                detail={"reason": "No completed technical interview simulation recorded."},
            )
        )

    # 7. communication (weight 10) - Phase 7
    if latest_intrv and latest_intrv.communication_score is not None:
        component_inputs.append(
            ComponentInput(
                key="communication",
                has_data=True,
                score=float(latest_intrv.communication_score),
                detail={"session_title": latest_intrv.title, "communication_score": latest_intrv.communication_score},
            )
        )
    else:
        component_inputs.append(
            ComponentInput(
                key="communication",
                has_data=False,
                detail={"reason": "No communication evaluations recorded yet."},
            )
        )

    # 8. experience (weight 10) - internships from onboarding
    exp_data = onboarding_data.get("experience", [])
    if exp_data and isinstance(exp_data, list) and len(exp_data) > 0:
        exp_score = min(100.0, 50.0 + len(exp_data) * 25.0)
        component_inputs.append(
            ComponentInput(
                key="experience",
                has_data=True,
                score=exp_score,
                detail={"items_count": len(exp_data)},
            )
        )
    else:
        component_inputs.append(
            ComponentInput(
                key="experience",
                has_data=False,
                detail={"reason": "No internships or verified experience listed."},
            )
        )

    return compute_readiness(component_inputs)


def upsert_daily_readiness_snapshot(profile: StudentProfile) -> ReadinessSnapshot:
    """
    Idempotent daily snapshot write for a profile.
    Uses current UTC date.
    """
    today = timezone.now().date()
    readiness = get_readiness_for_profile(profile)

    snapshot, _ = ReadinessSnapshot.objects.update_or_create(
        profile=profile,
        snapshot_date=today,
        defaults={
            "score": readiness["overall_score"],
            "components": readiness["components"],
            "weights_version": readiness["weights_version"],
            "confidence": readiness["confidence"],
            "drivers": {
                "strongest": readiness.get("strongest"),
                "weakest": readiness.get("weakest"),
                "biggest_gain": readiness.get("biggest_gain"),
                "insufficient_components": readiness.get("insufficient_components", []),
            },
        },
    )
    return snapshot
