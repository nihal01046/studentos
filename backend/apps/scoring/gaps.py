"""
GO StudentOS Pure Gap Analysis Engine
Zero ORM imports. Pure deterministic functions taking dataclasses and returning plain dicts.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional
from apps.scoring.weights import PROVENANCE_CONFIDENCE


@dataclass(frozen=True)
class SkillRequirement:
    slug: str
    name: str
    required_level: int
    weight: float
    is_core: bool = True


@dataclass(frozen=True)
class StudentSkillInput:
    slug: str
    name: str
    level: int
    provenance: str = "self"


def analyze_gaps(
    requirements: List[SkillRequirement],
    student_skills: List[StudentSkillInput],
) -> dict:
    """
    Computes deterministic skill gaps, match score, and prioritized actions.
    Honesty rule: gaps[] returns every requirement including met ones.
    """
    skill_map: Dict[str, StudentSkillInput] = {s.slug: s for s in student_skills}

    gaps = []
    total_weighted_req = 0.0
    total_weighted_achieved = 0.0
    critical_count = 0
    high_count = 0
    actionable_count = 0
    met_count = 0

    for req in requirements:
        weight = float(req.weight)
        req_level = float(req.required_level)
        total_weighted_req += req_level * weight

        student_skill = skill_map.get(req.slug)
        if student_skill:
            raw_level = float(student_skill.level)
            multiplier = PROVENANCE_CONFIDENCE.get(student_skill.provenance, 0.85)
            effective_level = round(raw_level * multiplier, 1)
            provenance = student_skill.provenance
        else:
            raw_level = 0.0
            effective_level = 0.0
            provenance = "none"

        gap_points = max(0.0, round(req_level - effective_level, 1))
        gap_ratio = (gap_points / req_level) if req_level > 0 else 0.0

        # Effective achieved contribution capped at required level
        achieved = min(req_level, effective_level)
        total_weighted_achieved += achieved * weight

        # Categorize priority band
        if gap_ratio >= 0.60:
            priority = "critical"
            status = "weak"
            critical_count += 1
            actionable_count += 1
            band_order = 0
        elif gap_ratio >= 0.35:
            priority = "high"
            status = "weak"
            high_count += 1
            actionable_count += 1
            band_order = 1
        elif gap_ratio >= 0.15:
            priority = "medium"
            status = "adequate"
            actionable_count += 1
            band_order = 2
        elif gap_ratio > 0.0:
            priority = "low"
            status = "adequate"
            actionable_count += 1
            band_order = 3
        else:
            priority = "none"
            status = "strong"
            met_count += 1
            band_order = 4

        # Impact on role match if this specific gap is closed
        match_gain = round((gap_points * weight) / total_weighted_req * 100, 1) if total_weighted_req > 0 else 0.0

        gaps.append({
            "slug": req.slug,
            "name": req.name,
            "required_level": req.required_level,
            "demonstrated_level": int(raw_level),
            "effective_level": effective_level,
            "provenance": provenance,
            "gap_points": gap_points,
            "gap_ratio": round(gap_ratio, 2),
            "weight": weight,
            "is_core": req.is_core,
            "priority": priority,
            "status": status,
            "match_gain": match_gain,
            "estimated_hours": round(gap_points * 1.2, 1),
            "_band_order": band_order,
        })

    # Sort gaps stably: band order -> weight (desc) -> gap points (desc)
    gaps.sort(key=lambda g: (g["_band_order"], -g["weight"], -g["gap_points"]))

    # Clean internal sort key
    for g in gaps:
        del g["_band_order"]

    match_percentage = round((total_weighted_achieved / total_weighted_req) * 100, 1) if total_weighted_req > 0 else 0.0

    # Generate up to 3 prioritized actions with real numbers cited
    top_actions = []
    actionable_gaps = [g for g in gaps if g["priority"] in ("critical", "high", "medium", "low")]

    for g in actionable_gaps[:3]:
        reason = (
            f"{g['priority'].capitalize()} gap: {g['name']} is required at {g['required_level']}% "
            f"and your verified level is {int(g['effective_level'])}%. "
            f"Closing it would add about {g['match_gain']} points to your role match."
        )
        top_actions.append({
            "skill_slug": g["slug"],
            "skill_name": g["name"],
            "priority": g["priority"],
            "gap_points": g["gap_points"],
            "estimated_hours": g["estimated_hours"],
            "reason": reason,
        })

    return {
        "match_percentage": match_percentage,
        "match_score": match_percentage,
        "summary": {
            "total_requirements": len(requirements),
            "met_requirements": met_count,
            "met": met_count,
            "actionable_gaps": actionable_count,
            "critical_gaps": critical_count,
            "critical": critical_count,
            "high_gaps": high_count,
            "high": high_count,
        },
        "gaps": gaps,
        "top_actions": top_actions,
    }
