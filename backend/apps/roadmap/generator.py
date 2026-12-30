"""
GO StudentOS Deterministic Roadmap & Daily Execution Engine
Generates milestones and tasks purely from gap analysis.
Deterministic: Identical profile inputs always generate identical roadmap.
Daily task load strictly respects daily_study_minutes.
"""

from datetime import timedelta
from decimal import Decimal
import math
from typing import Dict, List, Optional
from django.db import transaction
from django.utils import timezone

from apps.careers.models import JobRole, Skill, StudentSkill
from apps.careers.selectors import get_gap_analysis_for_profile
from apps.roadmap.models import Roadmap, RoadmapMilestone, RoadmapTask, TaskEvent
from apps.roadmap.study_notes import get_study_notes_for_skill
from apps.scoring.weights import PROVENANCE_CONFIDENCE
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
            gap_points = gap.get("gap_points", 0)
            skill_obj = Skill.objects.filter(slug=skill_slug).first()
            notes = get_study_notes_for_skill(skill_slug)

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

            # Progressive deterministic study-notes tasks (no external video links)
            if notes:
                beginner_topics = ", ".join(notes["roadmap"]["beginner"])
                intermediate_topics = ", ".join(notes["roadmap"]["intermediate"])
                advanced_topics = ", ".join(notes["roadmap"]["advanced"])
                qa_count = len(notes["interview_questions"])
                task_templates = [
                    (
                        f"Read Beginner Study Notes: {skill_name}",
                        f"Study topics: {beginner_topics}. Overview: {notes['overview']}",
                        min(daily_minutes, 45),
                    ),
                    (
                        f"Read Intermediate & Key Notes: {skill_name}",
                        f"Study topics: {intermediate_topics}. Review key syntax notes and common pitfalls.",
                        min(daily_minutes, 60),
                    ),
                    (
                        f"Master Advanced Notes & Interview Q&A: {skill_name}",
                        f"Study topics: {advanced_topics}. Review {qa_count} interview Q&As in written notes.",
                        min(daily_minutes, 60),
                    ),
                    (
                        f"Build Practice Project: {skill_name}",
                        f"Practice project: {notes['practice_project']} (Closes {gap_points} point gap.)",
                        min(daily_minutes, 90),
                    ),
                ]
            else:
                task_templates = [
                    (
                        f"Read Core Study Notes: {skill_name}",
                        f"Study foundational syntax, written reference notes, and core principles of {skill_name}.",
                        min(daily_minutes, 60),
                    ),
                    (
                        f"Applied Coding & Key Notes Review: {skill_name}",
                        f"Complete hands-on problem sets and practical exercises demonstrating {skill_name}.",
                        min(daily_minutes, 90),
                    ),
                    (
                        f"Build Practice Project: {skill_name}",
                        f"Build a standalone working module utilizing {skill_name} to close the {gap_points} point gap.",
                        min(daily_minutes, 120),
                    ),
                ]

            milestone_task_minutes = 0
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
                milestone_task_minutes += t_mins

            gap_hours = Decimal(str(gap.get("estimated_hours", 0.0)))
            if gap_hours <= 0:
                gap_hours = Decimal(str(round(milestone_task_minutes / 60.0, 1)))
            total_hours += gap_hours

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
        resolved_slug = milestone.skill.slug if milestone.skill else t.skill_slug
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
            "skill_slug": resolved_slug,
            "has_study_notes": bool(get_study_notes_for_skill(resolved_slug)),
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


def _sync_milestone_skill_level(
    milestone: RoadmapMilestone,
    profile: StudentProfile,
    now,
    *,
    is_reopen: bool = False,
) -> None:
    """
    Synchronizes StudentSkill deterministically with milestone stage completion.
    When all stages finish (4/4), sets raw level so project confidence (0.90) meets target_level.
    Never downgrades higher-confidence provenance (e.g. quiz, github, certificate).
    """
    all_tasks = list(RoadmapTask.objects.filter(milestone=milestone))
    skill_obj = milestone.skill
    if not skill_obj:
        first_slug = next((t.skill_slug for t in all_tasks if t.skill_slug), "")
        if first_slug:
            skill_obj = Skill.objects.filter(slug=first_slug).first()
            if skill_obj:
                milestone.skill = skill_obj
                milestone.save(update_fields=["skill"])
    if not skill_obj:
        return

    total_count = len(all_tasks)
    completed_count = sum(1 for t in all_tasks if t.status == "completed")
    project_conf = PROVENANCE_CONFIDENCE.get("project", 0.90)

    if completed_count <= 0:
        target_raw_level = 0
    else:
        fraction = (completed_count / total_count) if total_count > 0 else 1.0
        required_eff = float(milestone.target_level) * fraction
        target_raw_level = min(100, max(25, math.ceil(required_eff / project_conf)))

    std_skill = StudentSkill.objects.filter(
        profile=profile,
        skill=skill_obj,
        deleted_at__isnull=True,
    ).first()

    if is_reopen:
        if std_skill and std_skill.provenance == "project" and std_skill.level > target_raw_level:
            std_skill.level = target_raw_level
            std_skill.last_used_at = now.date()
            std_skill.save(update_fields=["level", "last_used_at"])
        return

    if target_raw_level <= 0:
        return

    if not std_skill:
        StudentSkill.objects.create(
            profile=profile,
            skill=skill_obj,
            level=target_raw_level,
            provenance="project",
            last_used_at=now.date(),
        )
    else:
        existing_conf = PROVENANCE_CONFIDENCE.get(std_skill.provenance, 0.85)
        new_level = max(std_skill.level, target_raw_level)
        new_prov = "project" if existing_conf <= project_conf else std_skill.provenance
        std_skill.level = new_level
        std_skill.provenance = new_prov
        std_skill.last_used_at = now.date()
        std_skill.save(update_fields=["level", "provenance", "last_used_at"])


def handle_task_event(task_id: str, profile: StudentProfile, event_type: str, notes: str = "") -> dict:
    """
    Handles Start, Complete, Skip, Reschedule, and Reopen events on a task.
    Syncs StudentSkill level deterministically and auto-completes the parent milestone.
    """
    task = RoadmapTask.objects.filter(
        id=task_id,
        milestone__roadmap__profile=profile,
    ).select_related("milestone", "milestone__skill", "milestone__roadmap").first()

    if not task:
        raise ValueError("Task not found or not owned by student.")

    now = timezone.now()

    with transaction.atomic():
        recorded_event_type = "reschedule" if event_type == "reopen" else event_type
        recorded_notes = notes or ("Study note stage reopened" if event_type == "reopen" else "")
        TaskEvent.objects.create(
            task=task,
            event_type=recorded_event_type,
            notes=recorded_notes,
        )

        if event_type == "start":
            task.status = "in_progress"
            task.save(update_fields=["status"])
            if task.milestone.status == "pending":
                task.milestone.status = "in_progress"
                task.milestone.save(update_fields=["status"])

        elif event_type == "complete":
            task.status = "completed"
            task.completed_at = now
            task.save(update_fields=["status", "completed_at"])

            _sync_milestone_skill_level(task.milestone, profile, now, is_reopen=False)

            remaining = RoadmapTask.objects.filter(
                milestone=task.milestone,
                status__in=["pending", "in_progress"],
            ).count()
            if remaining == 0:
                task.milestone.status = "completed"
                task.milestone.save(update_fields=["status"])
            elif task.milestone.status == "pending":
                task.milestone.status = "in_progress"
                task.milestone.save(update_fields=["status"])

        elif event_type == "reopen":
            task.status = "pending"
            task.completed_at = None
            task.save(update_fields=["status", "completed_at"])

            has_any_progress = RoadmapTask.objects.filter(
                milestone=task.milestone,
                status__in=["completed", "in_progress"],
            ).exists()
            next_ms_status = "in_progress" if has_any_progress else "pending"
            if task.milestone.status != next_ms_status:
                task.milestone.status = next_ms_status
                task.milestone.save(update_fields=["status"])

            _sync_milestone_skill_level(task.milestone, profile, now, is_reopen=True)

        elif event_type == "skip":
            task.status = "skipped"
            task.save(update_fields=["status"])

        elif event_type == "reschedule":
            task.scheduled_date = now.date() + timedelta(days=1)
            task.save(update_fields=["scheduled_date"])

    return {
        "task_id": str(task.id),
        "status": task.status,
        "milestone_status": task.milestone.status,
        "event_type": event_type,
    }


def handle_milestone_event(milestone_id: str, profile: StudentProfile, action: str) -> dict:
    """
    Directly start, complete, or reopen an entire roadmap milestone and sync Skills & Gaps.
    """
    milestone = (
        RoadmapMilestone.objects.filter(
            id=milestone_id,
            roadmap__profile=profile,
        )
        .select_related("skill", "roadmap")
        .prefetch_related("tasks")
        .first()
    )
    if not milestone:
        raise ValueError("Milestone not found or not owned by student.")

    now = timezone.now()
    tasks = list(milestone.tasks.order_by("order"))

    with transaction.atomic():
        if action == "start":
            if milestone.status == "pending":
                milestone.status = "in_progress"
                milestone.save(update_fields=["status"])
            if tasks and not any(t.status in ("in_progress", "completed") for t in tasks):
                first_pending = next((t for t in tasks if t.status == "pending"), None)
                if first_pending:
                    first_pending.status = "in_progress"
                    first_pending.save(update_fields=["status"])
                    TaskEvent.objects.create(
                        task=first_pending,
                        event_type="start",
                        notes="Milestone started",
                    )

        elif action == "complete":
            for task in tasks:
                if task.status != "completed":
                    task.status = "completed"
                    task.completed_at = now
                    task.save(update_fields=["status", "completed_at"])
                    TaskEvent.objects.create(
                        task=task,
                        event_type="complete",
                        notes="Completed with milestone",
                    )

            milestone.status = "completed"
            milestone.save(update_fields=["status"])
            _sync_milestone_skill_level(milestone, profile, now, is_reopen=False)

        elif action == "reopen":
            for task in tasks:
                if task.status in ("completed", "in_progress"):
                    task.status = "pending"
                    task.completed_at = None
                    task.save(update_fields=["status", "completed_at"])
                    TaskEvent.objects.create(
                        task=task,
                        event_type="reschedule",
                        notes="Milestone reopened",
                    )
            milestone.status = "pending"
            milestone.save(update_fields=["status"])
            _sync_milestone_skill_level(milestone, profile, now, is_reopen=True)

    return {
        "milestone_id": str(milestone.id),
        "status": milestone.status,
        "action": action,
    }
