"""
StudentOS Deterministic Résumé ATS & Section Analyzer
Zero LLM hallucination. Pure deterministic scoring based on section presence, metrics, and keyword coverage.
"""

import re
from typing import Dict, List, Optional
from apps.careers.models import JobRole, Skill
from apps.students.models import StudentProfile


def analyze_resume_content(raw_text: str, sections: dict, target_role: Optional[JobRole] = None) -> dict:
    """
    Computes deterministic ATS score and structured feedback.
    Total score = Section Completeness (60 pts) + Keyword Coverage (25 pts) + Measurable Metrics (15 pts).
    """
    text_lower = (raw_text or "").lower()

    # 1. Section Completeness (60 points total)
    section_scores = {
        "contact": 0,
        "education": 0,
        "skills": 0,
        "projects": 0,
        "experience": 0,
        "summary": 0,
    }

    # Contact Info (10 pts): email, phone, or github/linkedin
    has_email = bool(re.search(r"[\w\.-]+@[\w\.-]+\.\w+", raw_text or ""))
    has_phone = bool(re.search(r"(\+91[\-\s]?)?[6-9]\d{9}", raw_text or ""))
    if has_email and has_phone:
        section_scores["contact"] = 10
    elif has_email or has_phone:
        section_scores["contact"] = 5

    # Education (15 pts)
    edu_keywords = ["btech", "b.tech", "bca", "bsc", "mca", "university", "college", "degree", "cgpa", "gpa"]
    if any(k in text_lower for k in edu_keywords) or sections.get("education"):
        section_scores["education"] = 15

    # Skills (15 pts)
    if "skills" in text_lower or "technical skills" in text_lower or sections.get("skills"):
        section_scores["skills"] = 15

    # Projects (15 pts)
    if "projects" in text_lower or sections.get("projects"):
        section_scores["projects"] = 15

    # Summary or Experience (5 pts)
    if "summary" in text_lower or "objective" in text_lower or "experience" in text_lower or "internship" in text_lower:
        section_scores["summary"] = 5

    section_total = sum(section_scores.values())

    # 2. Keyword Coverage Against Target Role (25 points total)
    matched_skills = []
    missing_skills = []
    keyword_score = 15  # baseline credit if no target role set

    if target_role:
        role_skills = target_role.role_skills.select_related("skill").all()
        if role_skills.exists():
            matched = 0
            for rs in role_skills:
                skill_name_lower = rs.skill.name.lower()
                if skill_name_lower in text_lower:
                    matched += 1
                    matched_skills.append(rs.skill.name)
                else:
                    missing_skills.append(rs.skill.name)

            coverage_ratio = matched / len(role_skills)
            keyword_score = int(round(coverage_ratio * 25.0))

    # 3. Measurable Metrics Density (15 points total)
    # Counts percentages, numbers with units (e.g. 40%, 2x, 500+ users, 10ms)
    metric_matches = re.findall(r"\b\d+([%\+xX]|ms|s|k|M|users|requests)?\b", raw_text or "")
    # Filter out simple years like 2024, 2025
    valid_metrics = [m for m in metric_matches if m not in ("2020", "2021", "2022", "2023", "2024", "2025", "2026", "2027")]
    metric_count = len(valid_metrics)

    if metric_count >= 5:
        metric_score = 15
    elif metric_count >= 2:
        metric_score = 10
    elif metric_count >= 1:
        metric_score = 5
    else:
        metric_score = 0

    total_score = min(100, section_total + keyword_score + metric_score)

    # Missing section alerts
    missing_sections = []
    if section_scores["contact"] < 10:
        missing_sections.append("Ensure both your email address and phone number are clearly listed.")
    if section_scores["education"] == 0:
        missing_sections.append("Add an Education section specifying your degree, college, and graduation year.")
    if section_scores["skills"] == 0:
        missing_sections.append("Add a dedicated Skills section categorizing languages, frameworks, and tools.")
    if section_scores["projects"] == 0:
        missing_sections.append("Add a Projects section with descriptions of your technical projects.")
    if metric_score < 10:
        missing_sections.append("Quantify your project outcomes using measurable numbers (e.g. 'reduced load time by 30%', 'served 200+ users').")

    return {
        "ats_score": total_score,
        "breakdown": {
            "section_completeness": {"score": section_total, "max": 60, "details": section_scores},
            "keyword_coverage": {
                "score": keyword_score,
                "max": 25,
                "matched_count": len(matched_skills),
                "matched_skills": matched_skills[:10],
                "missing_skills": missing_skills[:10],
            },
            "metric_density": {"score": metric_score, "max": 15, "metric_count": metric_count},
        },
        "recommendations": missing_sections,
    }
