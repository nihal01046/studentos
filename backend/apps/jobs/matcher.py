"""
StudentOS Deterministic Job Match Calculator
Pure deterministic computation matching a student's demonstrated skills against a job's requirements.
"""

from typing import Dict, List
from apps.careers.models import Skill, StudentSkill
from apps.jobs.models import VerifiedJob
from apps.scoring.weights import PROVENANCE_CONFIDENCE
from apps.students.models import StudentProfile


def compute_job_match(profile: StudentProfile, job: VerifiedJob) -> dict:
    """
    Computes deterministic match score (0-100) between a student and a verified job.
    """
    student_skills = {
        s.skill.slug: s
        for s in StudentSkill.objects.filter(profile=profile, deleted_at__isnull=True).select_related("skill")
    }

    job_skills = list(job.skills_required.all())
    if not job_skills and job.role:
        # Fall back to role's core required skills
        role_skills = job.role.role_skills.select_related("skill").all()
        job_skills = [rs.skill for rs in role_skills]

    if not job_skills:
        return {"match_score": 50, "matched_skills": [], "missing_skills": []}

    total_skills = len(job_skills)
    matched = []
    missing = []
    total_effective_pct = 0.0

    for skill in job_skills:
        std_skill = student_skills.get(skill.slug)
        if std_skill:
            multiplier = PROVENANCE_CONFIDENCE.get(std_skill.provenance, 0.85)
            effective = (std_skill.level * multiplier) / 100.0
            total_effective_pct += min(1.0, effective)
            matched.append({"name": skill.name, "level": std_skill.level, "effective": round(effective * 100)})
        else:
            missing.append({"name": skill.name})

    score = int(round((total_effective_pct / total_skills) * 100))
    return {
        "match_score": min(100, max(0, score)),
        "matched_skills": matched,
        "missing_skills": missing,
        "total_required": total_skills,
    }
