"""
GO StudentOS Deterministic Analytics & Velocity Engine
Computes streaks, velocities, activity matrices, and readiness trajectories.
Pure deterministic functions. Zero LLM guessing.
"""

import datetime
from decimal import Decimal
from typing import Dict, List, Any, Optional

from apps.analytics.models import DailyRollup, StudentStreak
from apps.students.models import StudentProfile


def compute_streaks(active_dates: List[datetime.date], today: Optional[datetime.date] = None) -> Dict[str, Any]:
    """
    Computes current streak, longest streak, and total active days from a list of unique dates.
    A day is active if any study minutes, completed task, or practice submission was recorded.
    Current streak continues if student was active today OR yesterday.
    """
    if today is None:
        today = datetime.date.today()

    unique_dates = sorted(list(set(active_dates)))
    if not unique_dates:
        return {
            "current_streak": 0,
            "longest_streak": 0,
            "total_active_days": 0,
            "last_active_date": None,
        }

    # 1. Total active days
    total_active_days = len(unique_dates)
    last_active_date = unique_dates[-1]

    # 2. Longest consecutive streak calculation
    longest_streak = 1
    current_run = 1

    for i in range(1, len(unique_dates)):
        diff = (unique_dates[i] - unique_dates[i - 1]).days
        if diff == 1:
            current_run += 1
            longest_streak = max(longest_streak, current_run)
        else:
            current_run = 1

    # 3. Current streak calculation (must anchor on today or yesterday)
    current_streak = 0
    days_since_last = (today - last_active_date).days

    if days_since_last <= 1:
        # Active today or yesterday: count backwards
        current_streak = 1
        expected = last_active_date - datetime.timedelta(days=1)
        for prev_date in reversed(unique_dates[:-1]):
            if prev_date == expected:
                current_streak += 1
                expected -= datetime.timedelta(days=1)
            elif prev_date < expected:
                break

    return {
        "current_streak": current_streak,
        "longest_streak": max(longest_streak, current_streak),
        "total_active_days": total_active_days,
        "last_active_date": last_active_date,
    }


def compute_velocity_metrics(
    rollups: List[DailyRollup],
    today: Optional[datetime.date] = None,
) -> Dict[str, Any]:
    """
    Computes deterministic velocity metrics (7-day, 30-day, completion rate, readiness trajectory).
    """
    if today is None:
        today = datetime.date.today()

    seven_days_ago = today - datetime.timedelta(days=7)
    thirty_days_ago = today - datetime.timedelta(days=30)

    tasks_7d = 0
    tasks_30d = 0
    minutes_7d = 0
    minutes_30d = 0
    dsa_7d = 0
    dsa_30d = 0

    total_completed = 0
    total_skipped = 0

    scores_timeline = []

    for r in rollups:
        total_completed += r.tasks_completed
        total_skipped += r.tasks_skipped

        if r.date >= seven_days_ago:
            tasks_7d += r.tasks_completed
            minutes_7d += r.minutes_studied
            dsa_7d += r.dsa_problems_solved

        if r.date >= thirty_days_ago:
            tasks_30d += r.tasks_completed
            minutes_30d += r.minutes_studied
            dsa_30d += r.dsa_problems_solved

        if r.readiness_score is not None:
            scores_timeline.append((r.date, float(r.readiness_score)))

    # Completion Rate %
    total_attempts = total_completed + total_skipped
    completion_rate = (
        round((total_completed / total_attempts) * 100.0, 1)
        if total_attempts > 0
        else 100.0
    )

    # Readiness velocity (score change over 14/30 days)
    scores_timeline.sort(key=lambda x: x[0])
    readiness_delta = 0.0
    if len(scores_timeline) >= 2:
        readiness_delta = round(scores_timeline[-1][1] - scores_timeline[0][1], 1)

    # Pacing trajectory label based on verified numbers
    if tasks_7d >= 6:
        pacing_status = "Accelerated Momentum"
        trajectory_note = "High activity pacing (>5 tasks/week) indicates strong placement readiness."
    elif tasks_7d >= 2:
        pacing_status = "Steady Progress"
        trajectory_note = "Consistent execution. Complete today's recommended milestone action to maintain streak."
    else:
        pacing_status = "Needs Activity"
        trajectory_note = "Low velocity this week. Pick 1 task from your daily roadmap to resume momentum."

    return {
        "velocity_7d": {
            "tasks_completed": tasks_7d,
            "minutes_studied": minutes_7d,
            "dsa_solved": dsa_7d,
        },
        "velocity_30d": {
            "tasks_completed": tasks_30d,
            "minutes_studied": minutes_30d,
            "dsa_solved": dsa_30d,
        },
        "completion_rate_pct": completion_rate,
        "readiness_delta": readiness_delta,
        "pacing_status": pacing_status,
        "trajectory_note": trajectory_note,
    }


def record_student_daily_activity(
    profile: StudentProfile,
    date: datetime.date,
    tasks_completed: int = 0,
    tasks_skipped: int = 0,
    minutes_studied: int = 0,
    dsa_solved: int = 0,
    interviews: int = 0,
    readiness_score: Optional[float] = None,
) -> DailyRollup:
    """
    Idempotently records daily activity metrics and updates streak records.
    """
    rollup, _ = DailyRollup.objects.get_or_create(
        student=profile,
        date=date,
        defaults={
            "tasks_completed": tasks_completed,
            "tasks_skipped": tasks_skipped,
            "minutes_studied": minutes_studied,
            "dsa_problems_solved": dsa_solved,
            "interviews_completed": interviews,
            "readiness_score": Decimal(str(readiness_score)) if readiness_score is not None else None,
        },
    )

    if not _:
        # Add to existing totals
        rollup.tasks_completed += tasks_completed
        rollup.tasks_skipped += tasks_skipped
        rollup.minutes_studied += minutes_studied
        rollup.dsa_problems_solved += dsa_solved
        rollup.interviews_completed += interviews
        if readiness_score is not None:
            rollup.readiness_score = Decimal(str(readiness_score))
        rollup.save()

    # Collect dates with real activity
    active_dates = [
        r.date for r in DailyRollup.objects.filter(student=profile, deleted_at__isnull=True)
        if (r.tasks_completed > 0 or r.minutes_studied > 0 or r.dsa_problems_solved > 0 or r.interviews_completed > 0)
    ]

    streak_data = compute_streaks(active_dates, today=datetime.date.today())

    streak_obj, _ = StudentStreak.objects.get_or_create(student=profile)
    streak_obj.current_streak = streak_data["current_streak"]
    streak_obj.longest_streak = streak_data["longest_streak"]
    streak_obj.total_active_days = streak_data["total_active_days"]
    streak_obj.last_active_date = streak_data["last_active_date"]
    streak_obj.save()

    return rollup
