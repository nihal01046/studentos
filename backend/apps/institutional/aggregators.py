"""
StudentOS Institutional & College Aggregate Analytics
Computes privacy-preserving cohort readiness distributions, top skill gaps,
placement drive funnels, and platform administrative metrics.
Pure deterministic aggregation. Zero LLM guessing.
"""

from collections import Counter
from decimal import Decimal
from typing import Dict, List, Any, Optional

from apps.accounts.models import User
from apps.careers.models import StudentSkill
from apps.careers.selectors import get_gap_analysis_for_profile, get_readiness_for_profile
from apps.interviews.models import DSASubmission, InterviewSession
from apps.jobs.models import JobApplication, VerifiedJob
from apps.resumes.models import Resume
from apps.students.models import StudentProfile


def compute_cohort_readiness_distribution(
    college_id: Optional[str] = None,
    course: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Computes privacy-preserving readiness score distribution across a student cohort.
    Buckets scores into quartiles and calculates mean & median.
    """
    qs = StudentProfile.objects.filter(deleted_at__isnull=True)
    if college_id:
        qs = qs.filter(college_id=college_id)
    if course:
        qs = qs.filter(course__iexact=course)

    students = list(qs)
    total_students = len(students)

    if total_students == 0:
        return {
            "total_students": 0,
            "average_readiness": 0.0,
            "median_readiness": 0.0,
            "quartiles": {
                "0_25": {"count": 0, "percentage": 0.0},
                "26_50": {"count": 0, "percentage": 0.0},
                "51_75": {"count": 0, "percentage": 0.0},
                "76_100": {"count": 0, "percentage": 0.0},
            },
            "small_sample_warning": True,
        }

    scores = []
    for student in students:
        readiness = get_readiness_for_profile(student)
        scores.append(float(readiness.get("score", 50.0)))

    scores.sort()
    mean_score = round(sum(scores) / total_students, 1)

    # Median
    mid = total_students // 2
    median_score = (
        round(scores[mid], 1)
        if total_students % 2 != 0
        else round((scores[mid - 1] + scores[mid]) / 2.0, 1)
    )

    # Quartiles
    q_0_25 = sum(1 for s in scores if s <= 25)
    q_26_50 = sum(1 for s in scores if 25 < s <= 50)
    q_51_75 = sum(1 for s in scores if 50 < s <= 75)
    q_76_100 = sum(1 for s in scores if s > 75)

    return {
        "total_students": total_students,
        "average_readiness": mean_score,
        "median_readiness": median_score,
        "quartiles": {
            "0_25": {"count": q_0_25, "percentage": round((q_0_25 / total_students) * 100, 1)},
            "26_50": {"count": q_26_50, "percentage": round((q_26_50 / total_students) * 100, 1)},
            "51_75": {"count": q_51_75, "percentage": round((q_51_75 / total_students) * 100, 1)},
            "76_100": {"count": q_76_100, "percentage": round((q_76_100 / total_students) * 100, 1)},
        },
        "small_sample_warning": total_students < 5,
    }


def compute_cohort_skill_gaps(college_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Identifies the most frequent actionable skill gaps across students in an institution.
    """
    qs = StudentProfile.objects.filter(deleted_at__isnull=True)
    if college_id:
        qs = qs.filter(college_id=college_id)

    students = list(qs)
    total_cohort = len(students)
    if total_cohort == 0:
        return []

    gap_counter = Counter()

    for student in students:
        _, gap_analysis = get_gap_analysis_for_profile(student)
        top_actions = gap_analysis.get("top_actions", [])
        for action in top_actions:
            skill_name = action.get("skill_name")
            if skill_name:
                gap_counter[skill_name] += 1

    top_gaps = []
    for skill_name, count in gap_counter.most_common(5):
        pct = round((count / total_cohort) * 100, 1)
        top_gaps.append({
            "skill_name": skill_name,
            "students_affected_count": count,
            "affected_students_count": count,
            "prevalence_percentage": pct,
            "percentage": pct,
        })

    return top_gaps


def get_system_admin_metrics() -> Dict[str, Any]:
    """
    System-wide platform health metrics for admin dashboards.
    """
    from apps.institutional.models import CollegePlacementDrive, DriveApplication

    total_users = User.objects.filter(deleted_at__isnull=True).count()
    total_students = StudentProfile.objects.filter(deleted_at__isnull=True).count()
    total_resumes = Resume.objects.filter(deleted_at__isnull=True).count()
    total_jobs = VerifiedJob.objects.filter(deleted_at__isnull=True, is_active=True).count()
    total_applications = JobApplication.objects.filter(deleted_at__isnull=True).count()
    total_interviews = InterviewSession.objects.filter(deleted_at__isnull=True).count()
    total_dsa_submissions = DSASubmission.objects.count()
    total_drives = CollegePlacementDrive.objects.filter(deleted_at__isnull=True).count()
    total_drive_apps = DriveApplication.objects.filter(deleted_at__isnull=True).count()

    return {
        "total_users": total_users,
        "total_registered_users": total_users,
        "total_students": total_students,
        "total_student_profiles": total_students,
        "total_resumes_analyzed": total_resumes,
        "total_resumes_generated": total_resumes,
        "total_verified_jobs": total_jobs,
        "total_job_applications": total_applications,
        "total_interviews_conducted": total_interviews,
        "total_mock_interviews": total_interviews,
        "total_dsa_submissions": total_dsa_submissions,
        "total_placement_drives": total_drives,
        "total_drive_applications": total_drive_apps,
    }
