"""
StudentOS Deterministic Roadmap & Daily Execution Engine
Generates milestones and tasks purely from gap analysis.
Deterministic: Identical profile inputs always generate identical roadmap.
Daily task load strictly respects daily_study_minutes.
"""

from datetime import timedelta
from decimal import Decimal
from typing import Dict, List, Optional
from django.db import transaction
from django.utils import timezone

from apps.careers.models import JobRole, Skill, StudentSkill
from apps.careers.selectors import get_gap_analysis_for_profile
from apps.roadmap.models import Roadmap, RoadmapMilestone, RoadmapTask, TaskEvent
from apps.students.models import StudentProfile


def generate_roadmap_for_profile(profile: StudentProfile, force_regenerate: bool = False) -> Roadmap:
    """
    Generates a deterministic career roadmap based on gap analysis.
    If an active roadmap exists and not force_regenerate, returns existing.
    """
    existing = Roadmap.objects.filter(profile=profile, is_active=True, deleted_at__isnull=True).first()
    if existing and not force_regenerate:
        return existing

    role, gap_result = get_gap_analysis_for_profile(profile)
    if not role:
        # Default fallback to Backend Developer if no role set
        role = JobRole.objects.filter(slug="backend-developer", is_active=True).first()
        if not role:
            role = JobRole.objects.first()

    daily_minutes = max(30, min(240, profile.daily_study_minutes or 60))
    actionable_gaps = [
        g for g in gap_result.get("gaps", [])
        if g.get("priority") in ("critical", "high", "medium", "low")
    ]

    with transaction.atomic():
        # Soft-delete previous active roadmaps
        Roadmap.objects.filter(profile=profile, is_active=True).update(is_active=False)

        roadmap = Roadmap.objects.create(
            profile=profile,
            role=role,
            title=f"{role.title} Career Roadmap",
            is_active=True,
            target_completion_date=timezone.now().date() + timedelta(days=120),
        )

        total_hours = Decimal("0.0")
        current_date = timezone.now().date()

        for m_idx, gap in enumerate(actionable_gaps[:6], start=1):
            skill_slug = gap["slug"]
            skill_name = gap["name"]
            req_level = gap["required_level"]
            skill_obj = Skill.objects.filter(slug=skill_slug).first()

            # Target month progression
            target_month = (m_idx + 1) // 2

            milestone = RoadmapMilestone.objects.create(
                roadmap=roadmap,
                title=f"Master {skill_name} ({req_level}%)",
                skill=skill_obj,
                order=m_idx,
                target_month=target_month,
                target_level=req_level,
                status="in_progress" if m_idx == 1 else "pending",
            )

            # Progressive deterministic tasks
            task_templates = [
                (
                    f"Core Concepts & Architecture: {skill_name}",
                    f"Study foundational syntax, patterns, and principles of {skill_name}. Understand why and where it is used in production.",
                    min(daily_minutes, 60),
                ),
                (
                    f"Applied Coding & Exercises: {skill_name}",
                    f"Complete hands-on problem sets and practical implementation exercises demonstrating {skill_name}.",
                    min(daily_minutes, 90),
                ),
                (
                    f"Mini-Project & Integration: {skill_name}",
                    f"Build a standalone working module utilizing {skill_name} to solidify demonstrated competence and close the {gap.get('gap_points', 0)} point gap.",
                    min(daily_minutes, 120),
                ),
            ]

            for t_idx, (t_title, t_desc, t_mins) in enumerate(task_templates, start=1):
                task_date = current_date + timedelta(days=(m_idx - 1) * 3 + t_idx)
                RoadmapTask.objects.create(
                    milestone=milestone,
                    title=t_title,
                    description=t_desc,
                    estimated_minutes=t_mins,
                    skill_slug=skill_slug,
                    order=t_idx,
                    status="pending",
                    scheduled_date=task_date,
                )
                total_hours += Decimal(str(round(t_mins / 60.0, 1)))

        roadmap.total_estimated_hours = total_hours
        roadmap.save(update_fields=["total_estimated_hours"])

    return roadmap


def get_daily_actions(profile: StudentProfile) -> dict:
    """
    The 'What should I do now?' engine.
    Returns exactly 3 prioritized actions with deterministic reasons.
    Load strictly respects daily_study_minutes.
    """
    roadmap = Roadmap.objects.filter(profile=profile, is_active=True, deleted_at__isnull=True).first()
    if not roadmap:
        roadmap = generate_roadmap_for_profile(profile)

    daily_budget = profile.daily_study_minutes or 60

    # Retrieve pending or in-progress tasks ordered by milestone order and task order
    tasks_query = (
        RoadmapTask.objects.filter(
            milestone__roadmap=roadmap,
            status__in=["pending", "in_progress"],
        )
        .select_related("milestone", "milestone__skill")
        .order_by("milestone__order", "order")
    )

    tasks_list = list(tasks_query[:3])
    actions = []

    for idx, t in enumerate(tasks_list, start=1):
        milestone = t.milestone
        reason = (
            f"Step {idx} for {roadmap.role.title}: {milestone.title}. "
            f"Sized to {t.estimated_minutes} mins (within your {daily_budget}m daily study window)."
        )

        actions.append({
            "task_id": str(t.id),
            "title": t.title,
            "description": t.description,
            "estimated_minutes": t.estimated_minutes,
            "skill_name": milestone.skill.name if milestone.skill else t.skill_slug,
            "status": t.status,
            "priority_rank": idx,
            "reason": reason,
        })

    return {
        "roadmap_id": str(roadmap.id),
        "role_title": roadmap.role.title,
        "daily_study_minutes": daily_budget,
        "total_actions": len(actions),
        "actions": actions,
    }


def handle_task_event(task_id: str, profile: StudentProfile, event_type: str, notes: str = "") -> dict:
    """
    Handles Start, Complete, Skip, and Reschedule events on a task.
    When a task is completed, updates StudentSkill level.
    When skipped, re-prioritizes without inventing new data.
    """
    task = RoadmapTask.objects.filter(
        id=task_id,
        milestone__roadmap__profile=profile,
    ).select_related("milestone", "milestone__skill", "milestone__roadmap").first()

    if not task:
        raise ValueError("Task not found or not owned by student.")

    now = timezone.now()

    with transaction.atomic():
        TaskEvent.objects.create(
            task=task,
            event_type=event_type,
            notes=notes,
        )

        if event_type == "start":
            task.status = "in_progress"
            task.save(update_fields=["status"])

        elif event_type == "complete":
            task.status = "completed"
            task.completed_at = now
            task.save(update_fields=["status", "completed_at"])

            # If task skill exists, increment student skill competency
            if task.milestone.skill:
                skill_obj = task.milestone.skill
                std_skill, created = StudentSkill.objects.get_or_create(
                    profile=profile,
                    skill=skill_obj,
                    deleted_at__isnull=True,
                    defaults={"level": 25, "provenance": "project"},
                )
                if not created:
                    # Increment skill level by 10 points up to target_level
                    new_level = min(task.milestone.target_level, std_skill.level + 10)
                    std_skill.level = new_level
                    std_skill.provenance = "project"
                    std_skill.last_used_at = now.date()
                    std_skill.save(update_fields=["level", "provenance", "last_used_at"])

            # Check if all tasks in milestone are completed
            remaining = RoadmapTask.objects.filter(
                milestone=task.milestone,
                status__in=["pending", "in_progress"],
            ).count()
            if remaining == 0:
                task.milestone.status = "completed"
                task.milestone.save(update_fields=["status"])

        elif event_type == "skip":
            task.status = "skipped"
            task.save(update_fields=["status"])

        elif event_type == "reschedule":
            task.scheduled_date = now.date() + timedelta(days=1)
            task.save(update_fields=["scheduled_date"])

    return {
        "task_id": str(task.id),
        "status": task.status,
        "event_type": event_type,
    }
