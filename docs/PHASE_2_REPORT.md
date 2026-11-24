# StudentOS — Phase 2 Report: Skills, Gaps & Readiness

**Date:** 2026-11-24  
**Status:** Completed & Verified  
**Stack:** Django 5.0, DRF, Next.js 14, Tailwind CSS, TanStack Query  

---

## 1. Goal

Deliver Phase 2 of StudentOS:
- Reference catalog of 61 skills and 13 career roles with industry-grounded weights.
- `StudentSkill` model tracking competency (0–100) and provenance with confidence multipliers.
- `JobRole`, `JobRoleSkill`, and `CareerGoal` tracking target career objectives.
- Pure scoring engines (`apps/scoring/weights.py`, `apps/scoring/gaps.py`, `apps/scoring/readiness.py`) with zero ORM imports.
- `ReadinessSnapshot` model supporting idempotent daily upserts.
- Interactive Skills, Skill Gaps Matrix, and Job Readiness dashboard pages.
- Ground rules strictly enforced: no guessed numbers, neutral prior (50.0 `insufficient_data`) for unmeasured components, self-report discounted to 85%, strongest/weakest ranked by component's own score.

---

## 2. Architecture

```
StudentOS Phase 2 Seams:
[Next.js Client] 
   └── /skills, /dashboard 
         │ (HTTP Session Cookie)
[DRF Views: apps/careers/views.py]
   └── [apps/careers/selectors.py] (Database Seam)
          ├── queries StudentSkill, CareerGoal, JobRoleSkill
          └── constructs frozen dataclasses (SkillRequirement, StudentSkillInput, ComponentInput)
                 │
                 ▼
         [apps/scoring/ (Zero ORM Seam)]
                 ├── weights.py (COMPONENT_WEIGHTS sums to 100, PROVENANCE_CONFIDENCE)
                 ├── gaps.py (Pure deterministic gap analysis & prioritized actions)
                 └── readiness.py (Pure deterministic readiness score & confidence)
```

By decoupling `apps/scoring/` entirely from the Django ORM, the scoring engine is pure, portable, deterministic, and unit-tested with zero database dependencies.

---

## 3. Files Created & Modified

### Backend:
- `backend/apps/careers/models.py`: `Skill`, `StudentSkill`, `JobRole`, `JobRoleSkill`, `CareerGoal`, `ReadinessSnapshot`.
- `backend/apps/careers/management/commands/seed_reference.py`: Reference seed with 61 skills, 13 job roles, 111 role-skill requirement rows.
- `backend/apps/careers/selectors.py`: ORM queries constructing engine dataclasses, gap queries, readiness aggregation, and snapshot upsert.
- `backend/apps/careers/serializers.py`: Serializers for skills, roles, goals, gaps, and readiness.
- `backend/apps/careers/views.py`: API endpoints for student skills, career roles, goal, gaps, readiness, and snapshots.
- `backend/apps/careers/urls.py`: URL patterns mounted under `/api/v1/`.
- `backend/apps/scoring/weights.py`: Engine weights configuration (`WEIGHTS_VERSION = "2026.11.v1"`, `INSUFFICIENT_DATA_PRIOR = 50.0`).
- `backend/apps/scoring/gaps.py`: Pure gap analysis engine.
- `backend/apps/scoring/readiness.py`: Pure readiness scoring engine.
- `backend/apps/scoring/tests/test_scoring.py`: Pure engine unit tests.
- `backend/apps/careers/tests/test_careers_api.py`: API endpoint and isolation tests.

### Frontend:
- `frontend/src/app/(main)/skills/page.tsx`: Interactive 3-tab screen (My Skills, Skill Gaps Matrix, Job Readiness Breakdown).
- `frontend/src/app/(main)/dashboard/page.tsx`: Updated live cards for Job Readiness Score and Skill Gap Matrix.
- `frontend/src/lib/constants.ts`: Updated `Skills & Gaps` to `isBuilt: true, phase: 2`.
- `frontend/next.config.mjs`: Explicit Webpack path aliasing and build configuration.

### Tests:
- `tests/api/smoke_phase2.py`: Live server smoke verification script using Python standard library `urllib`.
- `tests/api/run_live_smoke.py`: Process manager launching server and executing smoke test.

---

## 4. Key Implementation Decisions

1. **Honesty Prior:** Any component lacking evidence (e.g., résumé not uploaded, no coding problems solved) receives a score of 50.0 with `status: "insufficient_data"`. Never 0.
2. **Provenance Discount:** Self-reported skills are discounted by 0.85 (`PROVENANCE_CONFIDENCE = 0.85`). Quiz and certificate validations count at 1.0/0.95.
3. **Section E Bug 11 Prevention:** Strongest and weakest components are strictly ranked by the component's own 0–100 score, avoiding false collisions when only one component is measured.
4. **Actionable Explanations:** Every gap action cites its exact numbers: e.g., `"Critical gap: Django is required at 75% and your verified level is 0%. Closing it would add about 13.1 points to your role match."`
5. **Idempotent Snapshot:** `ReadinessSnapshot` carries a `UNIQUE (profile, snapshot_date)` constraint; saving today's snapshot updates in-place.

---

## 5. Database Changes

- Created `careers_skills` with unique name, unique slug, and category index.
- Created `careers_student_skills` with UUID primary key, `level` check constraint `[0, 100]`, provenance index, and partial unique constraint `(profile, skill) WHERE deleted_at IS NULL`.
- Created `careers_job_roles` and `careers_job_role_skills` with unique `(role, skill)` and positive weight constraint.
- Created `careers_career_goals` with unique `(profile) WHERE is_primary`.
- Created `careers_readiness_snapshots` with unique `(profile, snapshot_date)` and score range constraint `[0, 100]`.
- Applied migration: `careers.0001_initial`.

---

## 6. API Changes

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/skills/mine/` | List declared skills with level and provenance |
| `PUT` | `/api/v1/skills/mine/` | Bulk update declared student skills |
| `GET` | `/api/v1/careers/roles/` | List active job roles |
| `GET` | `/api/v1/careers/roles/{slug}/` | Get job role detail with required skills matrix |
| `GET` | `/api/v1/careers/goal/` | Get primary career goal |
| `PUT` | `/api/v1/careers/goal/` | Set or update primary career goal |
| `GET` | `/api/v1/careers/gaps/` | Full gap analysis with match score & top 3 actions |
| `GET` | `/api/v1/careers/gaps/summary/` | Summary metrics of gaps |
| `GET` | `/api/v1/readiness/` | Real-time computed readiness score & confidence |
| `POST` | `/api/v1/readiness/snapshot/` | Idempotent daily snapshot creation/update |
| `GET` | `/api/v1/readiness/history/` | Historical daily readiness snapshots |

---

## 7. Testing (Pass Counts)

- **Backend Unit & API Tests:** 22/22 passed (`python manage.py test apps apps.scoring.tests`).
- **Migrations Check:** `python manage.py makemigrations --check --dry-run` reported `No changes detected`.
- **Deployment & Security Check:** `python manage.py check` reported `System check identified no issues (0 silenced)`.
- **Frontend Typecheck:** `npx tsc --noEmit` passed with 0 errors.
- **Frontend Production Build:** `next build` compiled all 14 routes statically and dynamically without errors.
- **Live Smoke Verification:** 9/9 checks passed (`python tests/api/run_live_smoke.py`).

---

## 8. Verification

Live execution output from `tests/api/run_live_smoke.py`:
```
=================================================================
StudentOS Phase 2 — Automated API Smoke Verification
=================================================================
[1/9] ✓ CSRF token acquired
[2/9] ✓ Registered student user: phase2_student_1795534718@example.com
      ✓ Authenticated session established
[3/9] ✓ Initial declared skills confirmed empty (0 items)
[4/9] ✓ Declared 3 skills with provenance (Python: self, Django: quiz, PostgreSQL: self)
[5/9] ✓ Primary career goal set to 'backend-developer'
[6/9] ✓ Gap analysis computed: Role Match = 32.9%, Actions = 3
[7/9] ✓ Readiness honesty contract verified (Score: 46/100, Confidence: low, Neutral prior: 50.0)
[8/9] ✓ Idempotent daily snapshot verified (Single record updated: 7c51cd2d-53e3-4f23-94a8-63f95470419d)
[9/9] ✓ Readiness history returned 1 snapshot(s)
=================================================================
ALL 9 PHASE 2 SMOKE CHECKS PASSED PERFECTLY!
=================================================================
```

---

## 9. Next Step

Advance to **Phase 3: Roadmap & Daily Execution**:
- Deterministic roadmap generator transforming gap analysis top actions into milestones and tasks.
- Daily planner sized to the student's `daily_study_minutes`.
- "What should I do now?" engine returning exactly 3 actions with reasons.
- Task status events (Start, Complete, Skip, Reschedule) without inventing new data.
