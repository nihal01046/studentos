"""
StudentOS Deterministic Interview Rubrics & Grounded AI Mentor
Computes interview rubric scores deterministically without LLM guessing.
AI Mentor cites verified student gaps and readiness numbers only.
"""

from typing import Dict, List
from apps.careers.selectors import get_gap_analysis_for_profile, get_readiness_for_profile
from apps.interviews.models import InterviewMessage, InterviewSession
from apps.students.models import StudentProfile


def evaluate_interview_session(session: InterviewSession) -> dict:
    """
    Evaluates an interview session deterministically based on exchanged messages.
    """
    candidate_messages = list(session.messages.filter(role="candidate").order_by("created_at"))
    if not candidate_messages:
        return {
            "overall_score": 50,
            "technical_score": 50,
            "communication_score": 50,
            "rubric_breakdown": {
                "technical_depth": "No candidate responses recorded.",
                "communication_clarity": "No candidate responses recorded.",
            },
            "recommendations": ["Participate in the dialogue by answering questions thoroughly."],
        }

    total_words = sum(len(m.content.split()) for m in candidate_messages)
    combined_text = " ".join(m.content.lower() for m in candidate_messages)

    # 1. Technical Depth Scoring (Max 100)
    # Check for technical architecture keywords
    tech_keywords = [
        "architecture", "latency", "throughput", "concurrency", "indexing",
        "database", "api", "rest", "cache", "redis", "postgres", "sql",
        "microservices", "complexity", "o(n)", "o(1)", "threads", "memory",
        "lock", "partition", "asynchronous", "queue", "jwt", "session"
    ]
    matched_tech = [k for k in tech_keywords if k in combined_text]
    # Pacing: base 40, +5 per matched technical concept up to 95
    tech_score = min(95, 40 + len(matched_tech) * 5)

    # 2. Communication Clarity Scoring (Max 100)
    # Check for structured responses (average words per answer in optimal range 30-150 words)
    avg_words = total_words / len(candidate_messages)
    if 30 <= avg_words <= 180:
        comm_score = 85
    elif avg_words < 30:
        comm_score = 60  # too brief
    else:
        comm_score = 75  # slightly verbose

    overall_score = int(round(0.6 * tech_score + 0.4 * comm_score))

    rubric_breakdown = {
        "technical_depth": {
            "score": tech_score,
            "concepts_cited": matched_tech[:6],
            "assessment": "Demonstrated sound engineering terminology and architectural considerations."
            if tech_score >= 70
            else "Needs more specific technical depth and concrete framework concepts.",
        },
        "communication_clarity": {
            "score": comm_score,
            "average_response_words": int(avg_words),
            "assessment": "Answers were well-structured and concise."
            if comm_score >= 80
            else "Work on expanding concise technical reasoning without filler words.",
        },
    }

    recommendations = []
    if tech_score < 75:
        recommendations.append("Explain trade-offs explicitly (e.g. why choose PostgreSQL over MongoDB, or why use Redis caching).")
    if avg_words < 30:
        recommendations.append("Provide more detailed context and problem decomposition in your answers.")

    return {
        "overall_score": overall_score,
        "technical_score": tech_score,
        "communication_score": comm_score,
        "rubric_breakdown": rubric_breakdown,
        "recommendations": recommendations,
    }


def generate_grounded_mentor_advice(profile: StudentProfile, query: str) -> dict:
    """
    Answers career questions by explicitly grounding citations in the student's
    actual gap analysis, readiness score, and target role.
    """
    role, gaps = get_gap_analysis_for_profile(profile)
    readiness = get_readiness_for_profile(profile)

    target_title = role.title if role else "Not selected yet"
    match_score = gaps.get("match_score", 0.0)
    readiness_score = readiness.get("score", 50)
    confidence = readiness.get("confidence", "low")

    top_actions = gaps.get("top_actions", [])
    primary_gap_name = top_actions[0]["skill_name"] if top_actions else None

    query_lower = query.lower()

    if not role:
        advice = (
            f"Deterministic Guidance Mode: You have not selected a target career role yet. "
            f"Your current Job Readiness Score is {readiness_score}/100 ({confidence} confidence). "
            f"Choose a target role in Skills & Gaps so StudentOS can compute your role-match gaps and prioritized actions."
        )
    elif "ready" in query_lower or "placement" in query_lower or "score" in query_lower:
        gap_clause = (
            f"To raise your readiness, prioritize closing your top gap in {primary_gap_name}."
            if primary_gap_name
            else "All tracked requirements for your target role are currently met."
        )
        advice = (
            f"Your current Job Readiness Score is computed at {readiness_score}/100 with {confidence} confidence. "
            f"Your role match for {target_title} currently stands at {match_score}%. "
            f"{gap_clause}"
        )
    elif "gap" in query_lower or "skill" in query_lower or "learn" in query_lower:
        next_step = top_actions[0]["reason"] if top_actions else "add your verified skills in Skills & Gaps"
        advice = (
            f"Based on your target role of {target_title}, you currently have {gaps['summary']['actionable_gaps']} actionable skill gaps. "
            f"Your highest priority action is: {next_step}."
        )
    else:
        advice = (
            f"Deterministic Guidance Mode: Looking at your profile for {target_title}, "
            f"your overall role match is {match_score}% and readiness score is {readiness_score}/100 ({confidence} confidence). "
            f"Focus on your computed roadmap tasks to close remaining priority gaps."
        )

    citations = [
        {"label": "Target Career Goal", "value": target_title},
        {"label": "Role Match Percentage", "value": f"{match_score}%" if role else "Not computed (no goal set)"},
        {"label": "Readiness Score", "value": f"{readiness_score}/100 ({confidence} confidence)"},
        {"label": "Top Priority Skill Gap", "value": primary_gap_name or "None identified"},
    ]

    return {
        "mode": "deterministic",
        "mode_notice": "Rule-based deterministic guidance grounded in your StudentOS records (no external LLM configured).",
        "advice": advice,
        "citations": citations,
    }
