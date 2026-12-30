"""
GO StudentOS Deterministic Interview Rubrics & Input-Analyzing Grounded Mentor
Evaluates interview transcripts and mentor questions by analyzing the candidate's
actual written input alongside verified GO StudentOS data (zero LLM guessing,
zero static predefined chat replies).
"""

import re
from typing import Dict, List, Optional
from apps.careers.models import JobRoleSkill
from apps.careers.selectors import (
    get_gap_analysis_for_profile,
    get_readiness_for_profile,
    get_student_skills,
)
from apps.interviews.analyzer import (
    CONCEPT_CATEGORIES,
    STAR_SIGNALS,
    TYPE_DIMENSIONS,
    analyze_candidate_answer,
)
from apps.interviews.models import DSAPracticeProblem, InterviewSession
from apps.roadmap.models import Roadmap
from apps.roadmap.study_notes import STUDY_NOTES_DATA
from apps.students.models import StudentProfile


def _get_role_skill_names(role) -> List[str]:
    if not role:
        return []
    return list(
        JobRoleSkill.objects.filter(role=role)
        .select_related("skill")
        .values_list("skill__name", flat=True)
    )


def evaluate_interview_session(session: InterviewSession) -> dict:
    """
    Evaluates an interview session deterministically by analyzing every candidate response
    across domain concepts, role skills, trade-offs, structure, and STAR/complexity criteria.
    Weighting remains fixed at 60% technical depth / 40% communication clarity.
    """
    candidate_messages = list(session.messages.filter(role="candidate").order_by("created_at"))
    if not candidate_messages:
        return {
            "overall_score": 0,
            "technical_score": 0,
            "communication_score": 0,
            "rubric_breakdown": {
                "technical_depth": {
                    "score": 0,
                    "concepts_cited": [],
                    "assessment": "No candidate responses recorded yet.",
                },
                "communication_clarity": {
                    "score": 0,
                    "average_response_words": 0,
                    "assessment": "Answer at least one question before evaluating.",
                },
            },
            "missing_areas": ["Candidate responses"],
            "recommendations": ["Provide structured answers explaining concepts, examples, and trade-offs."],
        }

    all_messages = list(session.messages.order_by("created_at"))
    role_skills = _get_role_skill_names(session.role)
    interview_type = session.interview_type or "technical"

    turn_analyses: List[dict] = []
    all_concepts: List[str] = []
    all_covered_dims = set()
    substantive_count = 0
    non_answer_count = 0
    tradeoff_turns = 0
    metric_turns = 0
    total_words = 0

    last_prompt = ""
    for msg in all_messages:
        if msg.role == "interviewer":
            last_prompt = msg.content
        elif msg.role == "candidate":
            analysis = analyze_candidate_answer(
                msg.content,
                interview_type=interview_type,
                role_skill_names=role_skills,
                last_prompt=last_prompt,
            )
            turn_analyses.append(analysis)
            total_words += analysis["word_count"]
            all_concepts.extend(analysis["detected_concepts"])
            all_covered_dims.update(analysis["covered_dimensions"])
            if analysis["is_non_answer"]:
                non_answer_count += 1
            else:
                substantive_count += 1
            if analysis["has_tradeoffs"]:
                tradeoff_turns += 1
            if analysis["has_metrics"]:
                metric_turns += 1

    unique_concepts = list(dict.fromkeys(all_concepts))
    total_turns = len(candidate_messages)
    substantive_ratio = substantive_count / max(1, total_turns)
    expected_dims = TYPE_DIMENSIONS.get(interview_type, TYPE_DIMENSIONS["technical"])
    missing_dims = [d for d in expected_dims if d not in all_covered_dims]

    # 1. Technical / Domain Depth Score (0..95) scaled strictly by actual answer substance
    if substantive_count == 0:
        tech_score = max(10, min(28, 12 + len(unique_concepts) * 4))
    else:
        dim_ratio = len(all_covered_dims) / max(1, len(expected_dims))
        concept_pts = min(35, len(unique_concepts) * 5)
        dim_pts = int(round(dim_ratio * 25))
        tradeoff_pts = 8 if tradeoff_turns > 0 else 0
        metric_pts = 7 if metric_turns > 0 else 0
        base_pts = 20
        raw_tech = base_pts + concept_pts + dim_pts + tradeoff_pts + metric_pts
        if non_answer_count > 0:
            raw_tech = int(round(raw_tech * (0.65 + 0.35 * substantive_ratio)))
        tech_score = max(15, min(95, raw_tech))

    # 2. Communication Clarity Score (0..95) based on structure, sentence clarity, and length
    avg_words = total_words / max(1, total_turns)
    avg_sentences = sum(t["sentence_count"] for t in turn_analyses) / max(1, total_turns)

    if substantive_count == 0:
        comm_score = max(15, min(40, int(avg_words * 3)))
    else:
        if 30 <= avg_words <= 180:
            comm_base = 82
        elif 18 <= avg_words < 30:
            comm_base = 66
        elif avg_words > 180:
            comm_base = 74
        else:
            comm_base = 42

        structure_bonus = 8 if avg_sentences >= 2.0 else 0
        clarity_bonus = 5 if (tradeoff_turns > 0 or metric_turns > 0) else 0
        penalty = int(round((non_answer_count / total_turns) * 25))
        comm_score = max(20, min(95, comm_base + structure_bonus + clarity_bonus - penalty))

    overall_score = int(round(0.6 * tech_score + 0.4 * comm_score))

    def _dim_name(dim_key: str) -> str:
        if interview_type == "behavioral":
            return str(STAR_SIGNALS.get(dim_key, {}).get("label", dim_key))
        return str(CONCEPT_CATEGORIES.get(dim_key, {}).get("label", dim_key))

    missing_labels = [_dim_name(d) for d in missing_dims]
    covered_labels = [_dim_name(d) for d in expected_dims if d in all_covered_dims]

    if tech_score >= 75:
        tech_assessment = (
            f"Strong depth across {len(unique_concepts)} concepts "
            f"({', '.join(unique_concepts[:5])})."
        )
    elif substantive_count == 0:
        tech_assessment = (
            "Responses were too brief or missing concrete concepts to demonstrate readiness."
        )
    else:
        tech_assessment = (
            f"Covered {', '.join(covered_labels) if covered_labels else 'basic points'} "
            f"({len(unique_concepts)} concepts), but missed depth in "
            f"{', '.join(missing_labels[:2]) if missing_labels else 'explicit trade-offs'}."
        )

    if comm_score >= 80:
        comm_assessment = (
            f"Clear, structured answers averaging {int(avg_words)} words across "
            f"{substantive_count}/{total_turns} substantive turn(s)."
        )
    elif substantive_count == 0:
        comm_assessment = "Answers lacked complete reasoning; aim for 2-4 structured sentences per question."
    else:
        comm_assessment = (
            f"Average {int(avg_words)} words/turn. Expand incomplete answers and justify trade-offs explicitly."
        )

    recommendations: List[str] = []
    for dim_key in missing_dims[:2]:
        probe = (
            STAR_SIGNALS.get(dim_key, {}).get("probe")
            if interview_type == "behavioral"
            else CONCEPT_CATEGORIES.get(dim_key, {}).get("probe")
        )
        if probe:
            recommendations.append(f"Strengthen {_dim_name(dim_key)}: {probe}")
    if tradeoff_turns == 0 and interview_type != "behavioral":
        recommendations.append("Justify explicit engineering trade-offs (pros/cons vs. alternatives).")
    if metric_turns == 0 and interview_type == "behavioral":
        recommendations.append("Add quantified results (latency, bugs fixed, % improvement) to complete STAR.")
    if avg_words < 25:
        recommendations.append("Aim for concise 30-120 word structured answers rather than one-line replies.")

    return {
        "overall_score": overall_score,
        "technical_score": tech_score,
        "communication_score": comm_score,
        "rubric_breakdown": {
            "technical_depth": {
                "score": tech_score,
                "concepts_cited": unique_concepts[:8],
                "covered_areas": covered_labels,
                "missing_areas": missing_labels,
                "assessment": tech_assessment,
            },
            "communication_clarity": {
                "score": comm_score,
                "average_response_words": int(avg_words),
                "substantive_turns": substantive_count,
                "total_turns": total_turns,
                "assessment": comm_assessment,
            },
        },
        "missing_areas": missing_labels,
        "recommendations": recommendations,
    }


def _find_mentioned_skills(query_lower: str) -> List[dict]:
    """Identify any curated catalog skills specifically referenced in the student's question."""
    matches: List[dict] = []
    for note in STUDY_NOTES_DATA:
        slug = note["slug"]
        name_lower = note["name"].lower()
        if slug == "c":
            if re.search(r"(?<![a-z0-9+#])c(?![a-z0-9+#])", query_lower):
                matches.append(note)
            continue
        if len(name_lower) <= 3:
            if re.search(rf"(?<![a-z0-9]){re.escape(name_lower)}(?![a-z0-9])", query_lower):
                matches.append(note)
        elif name_lower in query_lower or slug in query_lower:
            matches.append(note)
    return matches[:2]


def generate_grounded_mentor_advice(profile: StudentProfile, query: str) -> dict:
    """
    Analyzes the student's actual question/input, identifies mentioned skills, pasted practice answers,
    and module intents, and synthesizes a non-canned grounded response from GO StudentOS records.
    """
    text = (query or "").strip()
    query_lower = text.lower()
    words = re.findall(r"[a-zA-Z0-9_+#.-]+", query_lower)

    role, gaps = get_gap_analysis_for_profile(profile)
    readiness = get_readiness_for_profile(profile)
    student_skills = get_student_skills(profile)
    skill_by_slug = {s.skill.slug: s for s in student_skills}

    target_title = role.title if role else "Not selected yet"
    match_score = gaps.get("match_score", 0.0)
    readiness_score = readiness.get("score", 50)
    confidence = readiness.get("confidence", "none")
    top_actions = gaps.get("top_actions", [])
    primary_gap = top_actions[0] if top_actions else None
    primary_gap_name = primary_gap["skill_name"] if primary_gap else None

    mentioned_skills = _find_mentioned_skills(query_lower)

    critique_triggers = ["review", "feedback", "check my answer", "critique", "grade", "rate my"]
    is_answer_critique = any(t in query_lower for t in critique_triggers) or (
        len(words) >= 22 and not query_lower.endswith("?")
    )

    wants_interview = any(w in query_lower for w in ["interview", "mock", "behavioral", "star", "rubric", "followup"])
    wants_dsa = any(w in query_lower for w in ["dsa", "algorithm", "coding", "big-o", "leetcode", "problem"])
    wants_resume = any(w in query_lower for w in ["resume", "ats", "cv"])
    wants_github = any(w in query_lower for w in ["github", "repo", "portfolio", "project"])
    wants_roadmap = any(w in query_lower for w in ["roadmap", "study", "notes", "plan", "next", "focus", "learn"])
    wants_readiness = any(w in query_lower for w in ["ready", "readiness", "placement", "score", "gap", "weak", "improve"])

    sections: List[str] = []
    citations: List[dict] = [
        {"label": "Target Career Goal", "value": target_title},
        {"label": "Role Match Percentage", "value": f"{match_score}%" if role else "Not computed (no goal set)"},
        {"label": "Readiness Score", "value": f"{readiness_score}/100 ({confidence} confidence)"},
        {"label": "Top Priority Skill Gap", "value": primary_gap_name or "None identified"},
    ]

    if is_answer_critique:
        inferred_type = "behavioral" if any(w in query_lower for w in ["team", "deadline", "conflict", "project"]) else "technical"
        role_skill_names = _get_role_skill_names(role)
        answer_analysis = analyze_candidate_answer(
            text,
            interview_type=inferred_type,
            role_skill_names=role_skill_names,
        )
        detected = answer_analysis["detected_concepts"]
        missing = answer_analysis["missing_dimensions"]
        dim_labels = [
            (STAR_SIGNALS if inferred_type == "behavioral" else CONCEPT_CATEGORIES).get(d, {}).get("label", d)
            for d in missing[:2]
        ]
        if detected:
            sections.append(
                f"Input Analysis ({answer_analysis['word_count']} words): Detected concepts - {', '.join(detected[:6])}. "
                f"Trade-offs {'included' if answer_analysis['has_tradeoffs'] else 'missing'}; "
                f"missing depth in {', '.join(dim_labels) if dim_labels else 'follow-up edge cases'}."
            )
        else:
            sections.append(
                f"Input Analysis ({answer_analysis['word_count']} words): Did not detect specific engineering or STAR concepts. "
                "Add concrete system/code choices and justify why they outperform alternatives."
            )
        citations.append({"label": "Input Concepts Detected", "value": str(len(detected))})

    for sk_note in mentioned_skills:
        slug = sk_note["slug"]
        std_sk = skill_by_slug.get(slug)
        gap_entry = next((g for g in gaps.get("gaps", []) if g["slug"] == slug), None)
        cur_lvl = f"{std_sk.level}% ({std_sk.provenance})" if std_sk else "0% (not added)"
        req_str = (
            f"Required {gap_entry['required_level']}% (gap -{gap_entry['gap_points']} pts, {gap_entry['priority']})"
            if gap_entry
            else f"Outside {target_title}" if role else "No target role selected yet"
        )
        key_tip = sk_note["key_notes"][0]
        sections.append(
            f"{sk_note['name']} Analysis: Current level is {cur_lvl}; status: {req_str}. "
            f"Focus: {sk_note['overview']} Key note: {key_tip} "
            f"Practice project: {sk_note['practice_project']}"
        )
        citations.append({"label": f"{sk_note['name']} Status", "value": cur_lvl})

    if wants_interview:
        latest_intrv = (
            profile.interviews.filter(deleted_at__isnull=True, status="completed")
            .order_by("-created_at")
            .first()
        )
        if latest_intrv and latest_intrv.overall_score is not None:
            missing_areas = (latest_intrv.rubric_feedback or {}).get("missing_areas", [])
            missing_note = (
                f" Weak areas flagged: {', '.join(missing_areas[:2])}."
                if missing_areas
                else ""
            )
            sections.append(
                f"Mock Interview Analysis: Last completed session scored {latest_intrv.overall_score}/100 "
                f"(Technical {latest_intrv.technical_score}/100, Communication {latest_intrv.communication_score}/100).{missing_note}"
            )
            citations.append(
                {"label": "Latest Interview", "value": f"{latest_intrv.overall_score}/100"}
            )
        else:
            sections.append(
                "Mock Interview Analysis: No completed mock interview recorded yet (Interview & Communication components sit at the 50/100 prior). "
                "Start a session tailored to your role and explain trade-offs explicitly."
            )

    if wants_dsa:
        passed_dsa = profile.dsa_submissions.filter(passed=True).values("problem").distinct().count()
        total_problems = DSAPracticeProblem.objects.count()
        sections.append(
            f"DSA Track Analysis: {passed_dsa} of {total_problems} practice problems passed. "
            "Focus on stating your data structure choice, invariants, and Big-O time/space complexity."
        )
        citations.append({"label": "DSA Passed", "value": f"{passed_dsa}/{total_problems}"})

    if wants_resume:
        resume = (
            profile.resumes.filter(deleted_at__isnull=True, is_primary=True).first()
            or profile.resumes.filter(deleted_at__isnull=True).first()
        )
        if resume and resume.ats_score is not None:
            sections.append(
                f"Resume Analysis: Primary resume '{resume.title}' has an ATS score of {resume.ats_score}/100. "
                "Ensure target-role skills demonstrated on projects appear in Skills and quantified impact bullets."
            )
            citations.append({"label": "Resume ATS Score", "value": f"{resume.ats_score}/100"})
        else:
            sections.append(
                "Resume Analysis: No resume saved yet (Resume readiness sits at 50/100 insufficient_data). "
                "Create a resume in Resume Builder to compute your ATS compatibility score."
            )

    if wants_github:
        gh = getattr(profile, "github_profile", None)
        if gh and not gh.deleted_at and gh.last_synced_at:
            sections.append(
                f"GitHub Portfolio: Synced @{gh.username} with {gh.public_repos_count} repos "
                f"(Role Relevance: {gh.overall_relevance_score}%)."
            )
            citations.append({"label": "GitHub Relevance", "value": f"{gh.overall_relevance_score}%"})
        else:
            sections.append(
                "GitHub Portfolio: Not synced yet. Connect your GitHub username in GitHub Portfolio to measure real repositories."
            )

    if wants_roadmap:
        active_rdmp = (
            Roadmap.objects.filter(profile=profile, is_active=True, deleted_at__isnull=True)
            .prefetch_related("milestones")
            .first()
        )
        if active_rdmp:
            pending_ms = [m for m in active_rdmp.milestones.all() if m.status != "completed"]
            next_ms = pending_ms[0].title if pending_ms else "All milestones completed"
            sections.append(
                f"Career Roadmap: {len(pending_ms)} active/pending skill milestone(s) for {active_rdmp.role.title}. "
                f"Next milestone: {next_ms} via written study notes and practice projects."
            )
        elif not role:
            sections.append(
                "Career Roadmap: Choose a target job role in Skills & Gaps first so study notes and milestones align accurately."
            )

    if wants_readiness or (not sections and len(words) >= 4):
        if not role:
            sections.append(
                f"Current Profile Baseline: No target career role selected yet, and your Job Readiness Score is {readiness_score}/100 ({confidence} confidence). "
                "Choose a target role in Skills & Gaps so GO StudentOS can compute your role-match gaps and prioritized actions."
            )
        else:
            weakest = readiness.get("weakest")
            biggest_gain = readiness.get("biggest_gain")
            weak_clause = (
                f" Weakest component: {weakest['key'].replace('_', ' ')} ({weakest['score']}/100)."
                if weakest
                else ""
            )
            gain_clause = (
                f" Highest gain opportunity: {biggest_gain['key'].replace('_', ' ')} (+{biggest_gain['potential_gain_points']} pts)."
                if biggest_gain
                else ""
            )
            gap_action = (
                f" Top skill gap: {primary_gap['reason']}"
                if primary_gap
                else " All tracked role requirements are currently met."
            )
            sections.append(
                f"Readiness & Gap Analysis for {target_title}: Score is {readiness_score}/100 ({confidence} confidence) "
                f"with {match_score}% role match and {gaps['summary']['actionable_gaps']} actionable gap(s).{weak_clause}{gain_clause}{gap_action}"
            )
    elif not sections:
        sections.append(
            f"I received \"{text}\". Ask a specific question to analyze your data - for example: "
            f"ask about a skill (Python, SQL, Docker), your readiness ({readiness_score}/100), resume ATS, mock interview feedback, "
            "or paste a practice interview answer to critique."
        )

    advice = "\n\n".join(sections)

    return {
        "mode": "deterministic",
        "mode_notice": "Input-analyzing deterministic guidance grounded in your GO StudentOS records (no external LLM configured).",
        "advice": advice,
        "citations": citations,
    }
