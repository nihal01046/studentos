"""
GO StudentOS Academic Planner & Deadlines Engine
Deterministic exam revision plan generation. AI narrates only, never decides values.
"""

from datetime import date, timedelta
from typing import Dict, List
from django.utils import timezone
from apps.academics.models import Assignment, Exam, Subject, SubjectUnit
from apps.students.models import StudentProfile


def get_upcoming_deadlines(profile: StudentProfile, limit: int = 10) -> List[dict]:
    """
    Returns unified chronological list of upcoming academic deadlines (exams & assignments).
    Computes deterministic urgency based on remaining days.
    """
    today = timezone.now().date()
    deadlines = []

    # 1. Upcoming assignments
    assignments = (
        Assignment.objects.filter(
            subject__profile=profile,
            deleted_at__isnull=True,
            status="pending",
            due_date__gte=today - timedelta(days=2),  # show recently overdue or upcoming
        )
        .select_related("subject")
        .order_by("due_date")[:limit]
    )

    for asgn in assignments:
        days_left = (asgn.due_date - today).days
        urgency = "critical" if days_left <= 2 else "high" if days_left <= 7 else "medium" if days_left <= 14 else "low"
        deadlines.append({
            "id": str(asgn.id),
            "type": "assignment",
            "title": asgn.title,
            "subject_name": asgn.subject.name,
            "subject_code": asgn.subject.code,
            "subject_color": asgn.subject.color,
            "date": asgn.due_date.isoformat(),
            "days_remaining": days_left,
            "urgency": urgency,
            "status": asgn.status,
            "max_marks": asgn.max_marks,
        })

    # 2. Upcoming exams
    exams = (
        Exam.objects.filter(
            subject__profile=profile,
            deleted_at__isnull=True,
            exam_date__gte=today,
        )
        .select_related("subject")
        .order_by("exam_date")[:limit]
    )

    for exam in exams:
        days_left = (exam.exam_date - today).days
        urgency = "critical" if days_left <= 3 else "high" if days_left <= 7 else "medium" if days_left <= 14 else "low"
        deadlines.append({
            "id": str(exam.id),
            "type": "exam",
            "title": exam.title,
            "subject_name": exam.subject.name,
            "subject_code": exam.subject.code,
            "subject_color": exam.subject.color,
            "date": exam.exam_date.isoformat(),
            "days_remaining": days_left,
            "urgency": urgency,
            "target_marks": exam.target_marks,
            "weight_percentage": exam.weight_percentage,
        })

    # Sort unified deadlines by date ascending
    deadlines.sort(key=lambda d: d["date"])
    return deadlines[:limit]


def generate_exam_revision_plan(exam_id: str, profile: StudentProfile) -> dict:
    """
    Generates a deterministic day-by-day revision schedule for a specific exam.
    Paces unit reviews across available days until exam_date.
    """
    exam = Exam.objects.filter(id=exam_id, subject__profile=profile).select_related("subject").first()
    if not exam:
        raise ValueError("Exam not found or not owned by student.")

    today = timezone.now().date()
    days_left = (exam.exam_date - today).days

    if days_left < 1:
        days_left = 1

    units = list(SubjectUnit.objects.filter(subject=exam.subject).order_by("order"))
    if not units:
        # Default placeholder units if none entered yet
        unit_titles = ["Core Foundations & Theory", "Algorithms & Problem Patterns", "Past Paper Questions & Mock Drill"]
    else:
        unit_titles = [u.title for u in units]

    # Deterministic distribution of units across remaining days
    schedule = []
    units_count = len(unit_titles)

    for i in range(days_left):
        study_date = today + timedelta(days=i)
        # Cycle through units or allocate final 2 days for past papers
        if i == days_left - 1:
            session_title = "Comprehensive Formula & Key Theorem Quick Review"
            focus_units = ["All Units (Speed revision)"]
        elif i == days_left - 2 and days_left > 3:
            session_title = "Previous Year University Question Papers Drill"
            focus_units = ["Sample / Model Papers"]
        else:
            unit_idx = i % units_count
            session_title = f"Focused Study: {unit_titles[unit_idx]}"
            focus_units = [unit_titles[unit_idx]]

        schedule.append({
            "day_number": i + 1,
            "date": study_date.isoformat(),
            "session_title": session_title,
            "focus_units": focus_units,
            "allocated_minutes": 60,
        })

    return {
        "exam_id": str(exam.id),
        "exam_title": exam.title,
        "subject_name": exam.subject.name,
        "exam_date": exam.exam_date.isoformat(),
        "days_remaining": days_left,
        "target_marks": exam.target_marks,
        "total_sessions": len(schedule),
        "schedule": schedule,
    }
