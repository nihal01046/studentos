# StudentOS — Phase 4 Report: Academics & Exam Planner

**Date:** 2026-11-24  
**Status:** Completed & Verified  
**Stack:** Django 5.0, DRF, Next.js 14, Tailwind CSS, TanStack Query  

---

## 1. Goal

Deliver Phase 4 of StudentOS:
- Academic tracking: semester subjects, syllabus units, assignments, and exams.
- Unified upcoming-deadlines aggregator prioritizing exams and assignments by urgency (critical $\le 2$ days, high $\le 7$ days).
- Deterministic exam revision planner pacing study sessions across available days. AI narrates only; values are computed deterministically.
- Integration into the main dashboard: live upcoming academic deadlines alongside career roadmap execution.

---

## 2. Architecture

```
[Academic Models: apps/academics/models.py]
   ├── Subject (semester, credits, color)
   ├── SubjectUnit (status tracking)
   ├── Assignment (due_date, max_marks)
   └── Exam (exam_date, target_marks, weight)
             │
             ▼
[Academic Planner: apps/academics/planner.py]
   ├── get_upcoming_deadlines() -> Unified sorted timeline with urgency bands
   └── generate_exam_revision_plan() -> Day-by-day deterministic syllabus revision schedule
             │
             ▼
[API Views: apps/academics/views.py]
   └── Subjects CRUD, Assignments, Exams, Deadlines, Exam Plan
             │
             ▼
[Next.js Client: /academics & /dashboard]
```

---

## 3. Files Created & Modified

### Backend:
- `backend/apps/academics/apps.py`: Academics app config.
- `backend/apps/academics/models.py`: `Subject`, `SubjectUnit`, `Assignment`, `Exam`.
- `backend/apps/academics/planner.py`: `get_upcoming_deadlines`, `generate_exam_revision_plan`.
- `backend/apps/academics/serializers.py`: DRF serializers for academic entities.
- `backend/apps/academics/views.py`: API views for subjects, assignments, exams, deadlines, and plans.
- `backend/apps/academics/urls.py`: URL patterns mounted under `/api/v1/academics/`.
- `backend/apps/academics/tests/test_academics.py`: Unit tests for academics and isolation.

### Frontend:
- `frontend/src/app/(main)/academics/page.tsx`: Academic hub with subjects, deadlines, add forms, and revision plan modal.
- `frontend/src/app/(main)/dashboard/page.tsx`: Card 4 ("Upcoming Academic Deadlines") updated with live deadlines and urgency badges.
- `frontend/src/lib/constants.ts`: Updated `Academics: isBuilt: true, phase: 4`.

### Tests:
- `tests/api/smoke_phase4.py`: Live server smoke verification script.
- `tests/api/run_live_smoke.py`: Process manager executing Phase 2, 3, and 4 in succession.

---

## 4. Key Implementation Decisions

1. **Urgency Classification:** Deadlines are categorized deterministically:
   - $\le 2$ days: `critical` (immediate focus)
   - $3 - 7$ days: `high`
   - $8 - 14$ days: `medium`
   - $> 14$ days: `low`
2. **Deterministic Revision Plan:** Days remaining until the exam determine the pacing of syllabus units, with final days allocated to mock questions and formula drills.
3. **Data Isolation:** All queries filter by `subject__profile=profile`; students can never read or mutate other students' subjects, assignments, or marks.

---

## 5. Database Changes

- Created `academics_subjects` with `profile FK`, `semester`, `credits`, `color`.
- Created `academics_subject_units` with `subject FK`, `order`, `status`.
- Created `academics_assignments` with `subject FK`, `due_date`, `status`, `max_marks`.
- Created `academics_exams` with `subject FK`, `exam_date`, `weight_percentage`, `target_marks`.
- Applied migration: `academics.0001_initial`.

---

## 6. API Changes

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/academics/subjects/` | List student subjects with units |
| `POST` | `/api/v1/academics/subjects/` | Create semester subject |
| `GET` | `/api/v1/academics/subjects/{id}/` | Get subject detail |
| `DELETE` | `/api/v1/academics/subjects/{id}/` | Soft delete subject |
| `GET` | `/api/v1/academics/assignments/` | List assignments |
| `POST` | `/api/v1/academics/assignments/` | Add assignment |
| `GET` | `/api/v1/academics/exams/` | List exams |
| `POST` | `/api/v1/academics/exams/` | Add exam |
| `GET` | `/api/v1/academics/deadlines/` | Unified sorted deadlines with urgency |
| `GET` | `/api/v1/academics/exams/{id}/plan/` | Deterministic exam revision plan |

---

## 7. Testing (Pass Counts)

- **Backend Test Suite:** 31/31 passed (`python manage.py test apps apps.scoring.tests`).
- **Migrations Check:** `python manage.py makemigrations --check --dry-run` reported `No changes detected`.
- **Frontend Typecheck:** `npx tsc --noEmit` passed with 0 errors.
- **Frontend Production Build:** `next build` compiled 16 routes cleanly.
- **Live Smoke Verification:** All 7 Phase 4 checks passed cleanly.

---

## 8. Verification

```
Executing Phase 4 smoke tests...
=================================================================
StudentOS Phase 4 — Automated API Smoke Verification
=================================================================
[1/7] ✓ CSRF token acquired
[2/7] ✓ Registered student user: phase4_student_1795535570@example.com
      ✓ Authenticated session established
[3/7] ✓ Academic subject created: Database Management Systems (ID: 0df0aa3e-5bcf-4f0c-8fd8-d260d95df70e)
[4/7] ✓ Assignment scheduled for 2026-11-26 (2 days left)
[5/7] ✓ Exam scheduled for 2026-11-30 (6 days left)
[6/7] ✓ Unified deadlines returned 2 item(s) with correct urgency levels
[7/7] ✓ Deterministic revision plan generated (6 daily sessions)
=================================================================
ALL 7 PHASE 4 SMOKE CHECKS PASSED CLEANLY!
=================================================================
```

---

## 9. Next Step

Advance to **Phase 4.5: MVP Gate**:
- Run complete end-to-end user journey on clean database: Register $\to$ Onboard $\to$ Goal $\to$ Skills $\to$ Gaps $\to$ Roadmap $\to$ Today's 3 actions $\to$ Deadlines.
- Re-read every honesty rule and assert zero violations.
- Proceed to Phase 5–10 (Résumé, Jobs, Interview, GitHub, Analytics, Admin).
