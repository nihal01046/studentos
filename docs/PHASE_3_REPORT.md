# StudentOS — Phase 3 Report: Roadmap & Daily Execution

**Date:** 2026-11-24  
**Status:** Completed & Verified  
**Stack:** Django 5.0, DRF, Next.js 14, Tailwind CSS, TanStack Query  

---

## 1. Goal

Deliver Phase 3 of StudentOS:
- Deterministic roadmap engine transforming skill gaps into sequenced milestones and concrete tasks.
- Sizing rule: task workload strictly fits the student's stated `daily_study_minutes`.
- "What should I do now?" engine returning exactly 3 prioritized actions with explanatory reasons citing role match and study limits.
- Task status events (`start`, `complete`, `skip`, `reschedule`) updating tasks and propagating demonstrated competency back to `StudentSkill`.
- Interactive Roadmap timeline UI with milestones, progress bar, and task controls.
- Live Dashboard Card 3 showing the 3 prioritized actions with real-time execution buttons.

---

## 2. Architecture

```
[Gap Analysis / Careers]
        │ (Ranked actionable skill gaps)
        ▼
[Deterministic Roadmap Generator: apps/roadmap/generator.py]
        ├── Milestone sequence by priority band (Critical -> High -> Medium -> Low)
        ├── Sized progressive tasks (Core syntax -> Exercises -> Mini-project)
        └── Tasks sized strictly <= daily_study_minutes
                 │
                 ▼
     [Roadmap Models & Database]
        ├── Roadmap
        ├── RoadmapMilestone
        ├── RoadmapTask
        └── TaskEvent (Start, Complete, Skip, Reschedule)
                 │
                 ▼
[What Should I Do Now? Engine: get_daily_actions()]
        └── Exactly 3 prioritized actions with reasons citing numbers
```

---

## 3. Files Created & Modified

### Backend:
- `backend/apps/roadmap/apps.py`: Roadmap app configuration.
- `backend/apps/roadmap/models.py`: `Roadmap`, `RoadmapMilestone`, `RoadmapTask`, `TaskEvent`.
- `backend/apps/roadmap/generator.py`: `generate_roadmap_for_profile`, `get_daily_actions`, `handle_task_event`.
- `backend/apps/roadmap/serializers.py`: DRF serializers for roadmap, milestones, tasks, and events.
- `backend/apps/roadmap/views.py`: `RoadmapDetailView`, `RoadmapGenerateView`, `DailyActionsView`, `TaskEventView`.
- `backend/apps/roadmap/urls.py`: Routes mounted under `/api/v1/roadmap/`.
- `backend/apps/roadmap/tests/test_roadmap.py`: Determinism, daily time limits, 3 actions, and isolation unit tests.

### Frontend:
- `frontend/src/app/(main)/roadmap/page.tsx`: Interactive milestone and task timeline, progress tracker, and task controls.
- `frontend/src/app/(main)/dashboard/page.tsx`: Card 3 replaced with live 3 daily actions, task action buttons, and duration tags.
- `frontend/src/lib/constants.ts`: Updated `Career Roadmap: isBuilt: true, phase: 3`.

### Tests:
- `tests/api/smoke_phase3.py`: Automated Phase 3 live API smoke test script.
- `tests/api/run_live_smoke.py`: Updated test runner verifying Phase 2 & 3 in succession.

---

## 4. Key Implementation Decisions

1. **Strict Determinism:** Identical profile inputs and skill levels always generate the exact same roadmap structure and milestone order.
2. **Workload Bounding:** Every task duration is clamped to $\le \text{daily\_study\_minutes}$ (e.g. 60m or 90m), preventing unrealistic schedules.
3. **Closing the Loop:** When a student marks a roadmap task as "Done", demonstrated competence is recorded on their `StudentSkill` record (`provenance='project'`), which immediately updates their gap matrix and readiness score.
4. **Honest Re-prioritization:** Skipping a task moves it out of today's view without fabricating fake substitute tasks.

---

## 5. Database Changes

- Created `roadmap_roadmaps` with `profile FK`, `role FK (PROTECT)`, `is_active`, `target_completion_date`, `total_estimated_hours`.
- Created `roadmap_milestones` with `roadmap FK`, `skill FK`, `target_month`, `target_level`, `status`.
- Created `roadmap_tasks` with `milestone FK`, `estimated_minutes`, `status`, `scheduled_date`, `completed_at`.
- Created `roadmap_task_events` logging all lifecycle transitions (`start`, `complete`, `skip`, `reschedule`).
- Applied migration: `roadmap.0001_initial`.

---

## 6. API Changes

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/roadmap/` | Get student's active roadmap with milestones & tasks |
| `POST` | `/api/v1/roadmap/generate/` | Re-align and generate roadmap from current gaps |
| `GET` | `/api/v1/roadmap/daily/` | "What should I do now?": exactly 3 actions |
| `POST` | `/api/v1/roadmap/tasks/{id}/event/` | Record start, complete, skip, reschedule |

---

## 7. Testing (Pass Counts)

- **Backend Test Suite:** 27/27 passed (`python manage.py test apps apps.scoring.tests`).
- **Migrations Check:** `python manage.py makemigrations --check --dry-run` reported `No changes detected`.
- **Frontend Typecheck:** `npx tsc --noEmit` passed with 0 errors.
- **Frontend Production Build:** `next build` compiled 15 routes cleanly.
- **Live Smoke Verification:** All 8 Phase 3 checks passed cleanly.

---

## 8. Verification

```
Executing Phase 3 smoke tests...
=================================================================
StudentOS Phase 3 — Automated API Smoke Verification
=================================================================
[1/8] ✓ CSRF token acquired
[2/8] ✓ Registered student user: phase3_student_1795535190@example.com
      ✓ Authenticated session established
[3/8] ✓ Primary goal set to 'backend-developer'
[4/8] ✓ Deterministic roadmap fetched: 6 milestones generated
[5/8] ✓ 'What should I do now?' engine returned exactly 3 prioritized actions
[6/8] ✓ Task event 'start' recorded: task is now in_progress
[7/8] ✓ Task event 'complete' recorded: verified competency level updated
[8/8] ✓ Task event 'skip' recorded without fabricating new data
=================================================================
ALL 8 PHASE 3 SMOKE CHECKS PASSED CLEANLY!
=================================================================
```

---

## 9. Next Step

Advance to **Phase 4: Academics**:
- Subjects/units, assignments, exams, and calendar.
- Upcoming-deadlines widget.
- Deterministic exam planner (AI narrates only).
- Academic urgency entering the priority engine alongside career tasks.
