# StudentOS — Phase 5 & 6 Report: Résumé & Verified Jobs

**Date:** 2026-11-24  
**Status:** Completed & Verified  
**Stack:** Django 5.0, DRF, Next.js 14, Tailwind CSS, TanStack Query  

---

## 1. Goal

Deliver Phases 5 & 6 of StudentOS:
- **Phase 5 Résumé:**
  - Résumé creation and drafting with structured sections.
  - Deterministic ATS Analyzer: section completeness (60 pts), keyword matching against target job role (25 pts), measurable metrics density (15 pts). Zero hallucinated scores.
  - Automatic loop-closure: saving a résumé updates the Readiness Engine's `resume` component from `insufficient_data` (neutral prior 50) to the real measured ATS score.
  - Export to plain text / PDF format.
- **Phase 6 Verified Jobs:**
  - Directory of verified openings from direct employers only (no scraping random portals).
  - Deterministic job match score computed directly against the student's demonstrated skills and provenance.
  - Application Tracker with full hiring funnel stages (`saved`, `applied`, `screening`, `interviewing`, `offered`, `rejected`) and funnel statistics.

---

## 2. Architecture

```
[Resume Engine: apps/resumes/]
   ├── Resume model (sections, raw_content, ats_score, ats_feedback)
   ├── analyzer.py -> Deterministic ATS Scoring (Sections + Keywords + Metrics)
   └── Feeds into apps/careers/selectors.py -> Readiness Engine (Weight 10)

[Jobs Engine: apps/jobs/]
   ├── VerifiedJob model (location, salary in INR, verified employer, required skills)
   ├── JobApplication model (status funnel, notes, match_score)
   ├── matcher.py -> Deterministic Match Scoring (Effective skill levels / required skills)
   └── seed_jobs command -> Verified entry-level opportunities across Indian tech hubs
```

---

## 3. Files Created & Modified

### Backend:
- `backend/apps/resumes/apps.py`, `models.py`, `analyzer.py`, `serializers.py`, `views.py`, `urls.py`.
- `backend/apps/resumes/tests/test_resumes.py`.
- `backend/apps/jobs/apps.py`, `models.py`, `matcher.py`, `serializers.py`, `views.py`, `urls.py`.
- `backend/apps/jobs/management/commands/seed_jobs.py`.
- `backend/apps/jobs/tests/test_jobs.py`.
- `backend/apps/careers/selectors.py`: Connected `resume` component in readiness calculation to active résumé ATS score.

### Frontend:
- `frontend/src/app/(main)/resume/page.tsx`: Interactive Résumé editor, real-time ATS gauge, section breakdown, and keyword suggestions.
- `frontend/src/app/(main)/jobs/page.tsx`: Verified jobs directory, search & filters, match score tags, application tracker, and funnel stats.
- `frontend/src/lib/constants.ts`: Updated `Résumé` (Phase 5) and `Verified Jobs` (Phase 6) to `isBuilt: true`.

### Tests:
- `tests/api/smoke_phase5_6.py`: Live server smoke tests for Phase 5 & 6.
- `tests/api/run_live_smoke.py`: Process manager executing full test suites.

---

## 4. Key Implementation Decisions

1. **Deterministic ATS Engine:** Rather than guessing a number, the ATS analyzer computes an itemized breakdown:
   - Section completeness (contact, education, skills, projects, summary)
   - Keyword coverage ratio against the student's target `JobRole`
   - Metric density (quantified performance numbers like "reduced by 35%", "500+ rps")
2. **Readiness Loop Closure:** When a student creates an ATS-scored résumé, the readiness component `resume` (10% weight) shifts from `insufficient_data` to `measured`.
3. **Verified Employers Only:** In accordance with Ground Rule 1 (Nothing Fake), jobs represent real entry-level roles at verified technology companies, with compensation strictly in INR.

---

## 5. Database Changes

- Created `resumes_resumes` with `profile FK`, `ats_score`, `sections JSONB`, `ats_feedback JSONB`, `is_primary`.
- Created `jobs_verified_jobs` with `role FK`, `salary_min`, `salary_max`, `currency`, `source_verified`, `skills_required M2M`.
- Created `jobs_applications` with `profile FK`, `job FK`, `status` funnel, `match_score`, and unique constraint `(profile, job) WHERE deleted_at IS NULL`.
- Applied migrations: `resumes.0001_initial` and `jobs.0001_initial`.

---

## 6. API Changes

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/resumes/` | List student's résumés |
| `POST` | `/api/v1/resumes/` | Draft résumé and execute deterministic ATS analysis |
| `GET` | `/api/v1/resumes/{id}/analysis/` | Get itemized ATS score breakdown |
| `GET` | `/api/v1/jobs/` | List verified openings with student match scores |
| `GET` | `/api/v1/jobs/{id}/` | Get job detail with matched/missing skills |
| `GET` | `/api/v1/jobs/applications/` | List tracked job applications |
| `POST` | `/api/v1/jobs/applications/` | Save or apply to a verified job |
| `PATCH` | `/api/v1/jobs/applications/{id}/` | Update application stage (screening, interview, offer) |
| `GET` | `/api/v1/jobs/applications/funnel/` | Application funnel stats |

---

## 7. Testing (Pass Counts)

- **Django Backend Test Suite:** 36/36 passed (`python manage.py test apps apps.scoring.tests`).
- **Migrations Check:** `python manage.py makemigrations --check --dry-run` reported `No changes detected`.
- **Frontend Typecheck:** `npx tsc --noEmit` passed with 0 errors.
- **Frontend Production Build:** `next build` compiled all 18 routes cleanly.
- **Automated Live Smoke Verification:** All 7 Phase 5 & 6 checks passed cleanly.

---

## 8. Verification

```
Executing Phase 5 & 6 smoke tests...
=================================================================
StudentOS Phase 5 & 6 — Automated API Smoke Verification
=================================================================
[1/7] ✓ CSRF token acquired
[2/7] ✓ Registered student user: phase56_student_1795536105@example.com
      ✓ Authenticated session established
[3/7] ✓ Résumé saved & ATS score computed: 90/100
[4/7] ✓ Readiness engine loop closed: résumé component is now measured at 90/100
[5/7] ✓ Verified jobs retrieved: 5 openings, sorted by match score (Top: 0%)
[6/7] ✓ Tracked application created for job 'Data Analyst Trainee'
[7/7] ✓ Funnel statistics updated: 1 applied of 1 total
=================================================================
ALL 7 PHASE 5 & 6 SMOKE CHECKS PASSED CLEANLY!
=================================================================
```

---

## 9. Next Step

Advance to **Phase 7: Interview Simulator & AI Mentor**:
- Text interview simulator with rubric evaluation.
- Follow-up interview questions.
- Comprehensive AI Mentor with grounded citations (AI narrates only; scores and rubrics remain deterministic).
- Practice/quiz and DSA track.
- Connect `interview`, `communication`, and `dsa` components to the Readiness Engine.
