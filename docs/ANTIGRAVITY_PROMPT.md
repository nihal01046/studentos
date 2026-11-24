# StudentOS — Antigravity Build Brief

> **How to use this file.** Open your `studentos` folder in Google Antigravity, then paste
> **Section A (the initial prompt)** into the Agent pane. Antigravity will read the rest of this
> document itself — Section A tells it to. Re-paste **Section D (the phase card)** at the start
> of every phase so the agent never loses the constraints.

---

## Section A — the initial prompt (paste this)

```
You are building StudentOS in this repository: a career operating system for Indian college
students. Read docs/ANTIGRAVITY_PROMPT.md in full before you write any code, and follow it as
the specification. Begin with Phase 1 only — do not build anything from a later phase.

Ground rules that override any instinct to be helpful by adding more:

1. NOTHING FAKE. Never invent jobs, companies, certifications, achievements, GitHub activity,
   test scores, testimonials or résumé content. If data is absent, the UI says "Not provided" or
   "Not available". A placeholder literal like a hardcoded 68/100 is a defect, not a placeholder.
2. EVERY CONTROL WORKS OR IS LABELLED. No button theatre. Anything not yet built is either absent
   or visibly marked with the phase it arrives in. Never ship a control that silently does nothing.
3. NUMBERS ARE COMPUTED, NEVER GUESSED. Readiness, match and gap scores come from pure,
   deterministic, unit-tested functions. Show the breakdown for every score. Never let an LLM
   produce or adjust a number. AI may phrase an explanation; it may never decide a value.
4. AI NEVER WRITES TO THE DATABASE. The model proposes JSON; validated server-side code writes it.
   No exception to this.
5. NO UNNECESSARY TECH. Every dependency must earn its place. Do not add a library for something
   forty lines can do. Do not add a queue, cache, websocket or state machine before something
   needs it. Say why a dependency is needed in the commit that adds it.
6. MIGRATION DISCIPLINE. One migration per logical change. Never edit an applied migration. Never
   drop and recreate a database to fix history. `makemigrations --check` must stay clean.
7. SINGLE-BRANCH DISCIPLINE on models. All money in NUMERIC, never float. All timestamps UTC in
   the DB. Soft delete for anything a user can delete. Index every foreign key.
8. ACCESSIBILITY IS NOT OPTIONAL. Labels on every input, visible focus rings, status never
   communicated by colour alone, real heading order, keyboard-operable everything, dialogs that
   trap focus and close on Escape.
9. RESPONSIVE AT 390 / 820 / 1440 px. No horizontal overflow at any width. Test all three.
10. TESTS ARE PART OF THE DELIVERABLE, not a follow-up. Every engine gets pure unit tests. Every
    endpoint gets happy path, 401, cross-user 404, and validation-400 tests.

Before writing code, produce a plan: the file tree you intend to create, the models with their
fields and constraints, and the endpoint list. Wait for my approval of the plan. Then build.

After each phase, stop and report in this format: Goal, Architecture, Files created, Key
implementation decisions, Database changes, API changes, Frontend changes, Testing (with real
pass counts), Verification (what you actually ran and saw), Next step. Leave the project
runnable at the end of every phase.
```

---

## Section B — what the product is

StudentOS answers one question at any moment: **"What should I do next?"**

It is not a chatbot. It is a personal career operating system for Indian college students
(BCA, BSc CS, BTech, MCA). The thesis in one screen:

| Question the student has | Where the answer lives |
|---|---|
| Where am I? | Job Readiness Score — deterministic, explainable |
| Where do I want to go? | Target career role |
| What am I missing? | Skill-gap matrix for that role |
| What do I do today? | Today's tasks |
| What do I do **next**? | Three prioritized actions, each with a reason |
| Am I improving? | Progress analytics |
| Can I get a job? | Placement readiness — a signal, never a guarantee |

**Non-goals.** No fabricated job listings. No "AI will get you placed" claims. No gamification
that rewards busywork. No feature that shows a number it cannot compute from real data.

---

## Section C — verified technical specification

This section is not a sketch. Every value below is from a working, tested implementation, so it
can be reproduced exactly.

### C.1 Stack

**Backend:** Python 3.12+, Django 5.0, Django REST Framework, PostgreSQL 16+, `psycopg[binary]`,
`djangorestframework-simplejwt`, `drf-spectacular`, `django-cors-headers`, `argon2-cffi`, `Pillow`.

**Frontend:** Next.js (App Router) + TypeScript, Tailwind CSS, TanStack Query, React Hook Form +
Zod, `next-themes`, `lucide-react`, Vitest.

**Do not add:** Redux, GraphQL, a component library on top of Tailwind, styled-components, an ORM
wrapper, Celery before there is background work, Docker before there is a deployment target.

### C.2 Repository layout

```
studentos/
├── backend/
│   ├── config/settings/{base,dev,prod,test}.py   base → env-specific overrides
│   ├── config/{urls,wsgi,asgi}.py
│   ├── apps/common/       responses, exceptions, pagination, permissions, throttles,
│   │                      models (TimeStamped, SoftDelete), middleware, schema helpers
│   ├── apps/accounts/     User, tokens, consents, auth services + views
│   ├── apps/students/     StudentProfile, Education, onboarding engine
│   ├── apps/careers/      College, Skill, StudentSkill, JobRole, JobRoleSkill,
│   │                      CareerGoal, ReadinessSnapshot, seed_reference, seed_demo
│   ├── apps/scoring/      weights.py, gaps.py, readiness.py  ← pure, no ORM imports
│   └── requirements/{base,dev}.txt
├── frontend/
│   ├── src/app/           landing, legal, (auth)/*, (main)/*, onboarding
│   ├── src/components/{ui,layout}/
│   ├── src/features/{auth,onboarding,dashboard,settings,careers}/
│   └── src/lib/{api,query,session,types,constants}
├── tests/api/smoke.py      end-to-end API script against a live stack
├── tests/e2e/smoke.spec.mjs Playwright browser script
└── docs/
```

### C.3 The response envelope — non-negotiable

Every successful response:

```json
{ "success": true, "data": {}, "message": "Operation completed successfully" }
```

Every failure:

```json
{ "success": false, "error": { "code": "VALIDATION_ERROR", "message": "Invalid input", "details": { "field": ["reason"] } } }
```

Implement this **once**, in the renderer and the DRF exception handler — never per view.
Error codes: `VALIDATION_ERROR` 400, `NOT_AUTHENTICATED` 401, `PERMISSION_DENIED` 403,
`NOT_FOUND` 404, `CONFLICT` 409, `RATE_LIMITED` 429, `INTERNAL_ERROR` 500.
`details` is always a field-keyed map so forms can map errors to inputs without guessing.

### C.4 Authentication design

- Custom `User` on `AbstractBaseUser` — **email is the login field**, no username.
- Argon2 password hashing.
- Session cookie auth for the web client (`HttpOnly`, `SameSite=Lax`), JWT endpoints kept for a
  future mobile client.
- Email verification and password reset: **single-use tokens stored only as SHA-256 hashes**,
  24 h and 1 h expiry respectively.
- Password reset always returns 202 regardless of whether the account exists — no enumeration.
- Login errors are generic; never reveal whether the email is registered.
- Changing a password keeps the current device signed in and signs out all other sessions.
- Account deletion requires the password **plus** a typed `DELETE`, then anonymises PII
  immediately (email → `deleted+<id>@invalid`) and revokes sessions.
- `role`, `plan`, `is_staff` are **never writable** by the user, no matter what the payload says.
  A test must prove this.
- CSRF: unsafe methods require the token; fetch `/auth/csrf/` once before the first mutation.

### C.5 Data model (fields worth getting right the first time)

**`StudentProfile`** (one per user, soft-delete)
`college FK`, `course`, `branch`, `current_year`, `current_semester`, `graduation_year`, `state`,
`city`, `timezone`, `target_job_role FK`, `target_salary_min/max NUMERIC(12,2)`, `currency`,
`preferred_work_mode` (remote/onsite/hybrid/any), `preferred_locations JSONB`,
`daily_study_minutes`, `github_username`, `linkedin_url`, `onboarding_step`,
`onboarding_completed`, `onboarding_completed_at`, `onboarding_data JSONB` (per-step drafts),
`privacy_settings JSONB`, `notification_settings JSONB`, `locale`.

**`Skill`** — `name UNIQUE`, `slug UNIQUE`, `category` (language/framework/database/tool/concept/soft).

**`StudentSkill`** — `profile + skill`, `level SMALLINT CHECK 0–100`, `provenance`
(self/project/quiz/github/certificate), `evidence JSONB`, `last_used_at`.
Partial unique `(profile, skill) WHERE deleted_at IS NULL`.

**`JobRole`** — `slug UNIQUE`, `title`, `family` (backend/frontend/fullstack/data/devops/security/
design/mobile), `is_active`.
**`JobRoleSkill`** — `role + skill UNIQUE`, `required_level SMALLINT CHECK 0–100`,
`weight NUMERIC(4,2) CHECK > 0`, `is_core`.

**`CareerGoal`** — `profile`, `role FK PROTECT`, `is_primary`; partial unique
`(profile) WHERE is_primary`.

**`ReadinessSnapshot`** — `profile`, `snapshot_date`, `score SMALLINT CHECK 0–100`,
`components JSONB`, `weights_version`, `confidence` (none/low/medium/high), `drivers JSONB`;
**UNIQUE `(profile, snapshot_date)`** so the daily write is an idempotent upsert.

Every model: explicit `db_table`, named indexes, named constraints, `__str__`.

### C.6 The 15-step onboarding (keep all 15)

Each step validates on its own and commits to real models — drafts in `onboarding_data`, real
values on the profile. Resumable on any device: the current step comes from the server.

| # | Key | Title | Required | Consumes |
|---|---|---|---|---|
| 1 | personal | Personal information | ✅ | name, state, city |
| 2 | education | Education | ✅ | college (search or free text), course, year |
| 3 | skills | Current skills | ✅ | skills + levels → `StudentSkill` |
| 4 | interests | Career interests | ✅ | interest areas |
| 5 | target_role | Target job role | ✅ | `target_job_role` |
| 6 | salary | Target salary range | | salary band, currency |
| 7 | location | Preferred work location | | work mode, cities |
| 8 | study_time | Available study time | | `daily_study_minutes` |
| 9 | projects | Existing projects | | projects |
| 10 | experience | Internships and certifications | | experience |
| 11 | github | GitHub profile | | `github_username` |
| 12 | linkedin | LinkedIn profile | | `linkedin_url` |
| 13 | resume | Resume upload | deferred | labelled: arrives with the Résumé module |
| 14 | academics | Academic information | | subjects |
| 15 | roadmap | First career roadmap | deferred | labelled: generated once the roadmap engine ships |

Steps 13 and 15 are **deliberately deferred** and must say so in the UI — they end with a
"Skip for now" action, not a fake upload control. `GET /profile/onboarding/` returns
`current_step`, `total_steps`, `completed_steps[]`, `missing_required[]`, and per-step
`{number, key, title, required, deferred, deferred_note, is_complete}`.
`POST /profile/onboarding/complete/` **refuses** while a required step is missing and returns the
exact `missing[]`.

### C.7 Endpoints for Phases 1–2

**`/api/v1/auth/`** — `register/`, `verify-email/`, `resend-verification/`, `login/`, `logout/`,
`me/` (GET/PATCH), `password/forgot/`, `password/reset/`, `password/change/`, `account/` (DELETE),
`csrf/`, plus `token/` + `token/refresh/` for JWT.

**`/api/v1/profile/`** — `''` (GET/PATCH), `preferences/`, `onboarding/`, `onboarding/complete/`,
`reference/skills/`, `reference/roles/`, `reference/colleges/?q=`.

**Phase 2** — `GET|PUT /skills/mine/`, `GET /careers/roles/`, `GET /careers/roles/{slug}/`,
`GET|PUT /careers/goal/`, `GET /careers/gaps/?role=<slug>`, `GET /careers/gaps/summary/`,
`GET /readiness/`, `POST /readiness/snapshot/`, `GET /readiness/history/`.

**Rate limits:** register 5/min/IP, login 10/min/IP, password reset 3/hour/account,
authenticated default 300/min, anonymous 30/min/IP.

### C.8 Scoring — reproduce these rules exactly

**Readiness weights** (`WEIGHTS_VERSION = "2026.11.v1"`, must sum to 100):

| Component | Weight |
|---|---:|
| technical_skills | 25 |
| projects | 15 |
| dsa | 10 |
| resume | 10 |
| github | 10 |
| interview | 10 |
| communication | 10 |
| experience | 10 |

**The honesty rules:**

1. A component with **no inputs scores 50 with `status: "insufficient_data"` — never 0.** Scoring a
   student zero for a résumé they have not uploaded is a false statement about them. Hardcode the
   prior as `INSUFFICIENT_DATA_PRIOR = 50.0` and assert it in a test.
2. Self-reported skill levels are multiplied by **0.85** (`PROVENANCE_CONFIDENCE`); quiz/verified
   evidence counts at 1.0. An optimistic claim must never outrank demonstrated ability.
3. The payload always carries `confidence` (none/low/medium/high), `explanation`,
   `disclaimer`, `insufficient_components[]`, and per-component `detail`.
4. `strongest`/`weakest` rank by the component's **own 0–100 score**. `biggest_gain` is the
   score × weight opportunity. Do not rank strongest by weighted contribution — with one measured
   component that makes "strongest" and "weakest" the same thing, which is a bug I already hit.
5. Improving a skill can never lower the score. Test it.

**Gap analysis.** `effective = level × provenance_confidence`;
`gap_ratio = (required − effective) / required`; bands: ≥0.60 critical, 0.35–0.60 high,
0.15–0.35 medium, else low. Sort by band → requirement weight → gap size (stable, reproducible).
`gaps[]` returns **every** requirement including met ones (`priority: "none"`, `status: "strong"`);
`summary.gaps` counts only actionable ones. Return at most 3 ranked actions, each with a
`reason` citing its own numbers ("Critical gap: Django is required at 75% and your verified level
is 0%. Closing it would add about 13.1 points to your role match."). `estimated_hours ≈ gap × 1.2`,
labelled an estimate in both API and UI.

**Architecture rule that makes this testable:** `apps/scoring/` must import **nothing** from the
ORM. It takes frozen dataclasses and returns plain dicts. `apps/careers/selectors.py` is the only
place that queries for scoring. That seam is what lets the engines be unit-tested without a
database and reused by later phases.

### C.9 Reference data (real, curated, admin-editable)

61 skills across 6 categories, **13 job roles** (Backend Developer, Java Developer, .NET
Developer, Python Developer, Data Analyst, Data Scientist, UI/UX Designer, Cloud Engineer, DevOps
Engineer, Frontend Developer, Full Stack Developer, Mobile Developer, Cybersecurity Analyst), and
**108 role-skill matrix rows** with required levels and weights. Seed via
`manage.py seed_reference` (idempotent, safe for production).

`manage.py seed_demo` creates **fictional accounts only**: `example.com` emails, reserved
fictional phone ranges, `is_demo=true` where the column exists, refused entirely when
`SEED_DEMO_DATA=false`.

### C.10 Frontend architecture rules

- **One API client** (`src/lib/api.ts`) hitting same-origin paths so the session cookie stays
  first-party. Server state in TanStack Query; no `useEffect` data fetching.
- **Never detect a session from `document.cookie`** — the cookie is `HttpOnly` by design, so
  JavaScript cannot see it and a client-side check would report every signed-in user as signed
  out. Ask the server (`/auth/me/`) and treat 401 as a normal state.
- Server-owned fields stay read-only in serializers *and* disabled in the UI.
- Every page has an explicit loading state and an error state that explains recovery.
- Destructive actions confirm, name the object, and offer undo where possible.
- Nav shows the whole product from day one, with unbuilt destinations carrying a phase badge
  instead of pretending to work.

### C.11 Testing standard to hit

| Suite | Shape |
|---|---|
| Pure engine tests | no DB; assert the honesty contract, not just arithmetic |
| API tests | per endpoint: happy path, 401, cross-user 404, validation 400 |
| Frontend unit | `vitest` on schemas, API error handling, pure formatters |
| API smoke script | one real registration → onboarding → skills → gaps → readiness cycle |
| Browser smoke | Playwright: register → onboard → dashboard, plus 390/820/1440 px |

Reference targets: 112 backend tests, 25 frontend tests, 64 API checks, 36 browser checks, with
`tsc --noEmit`, `next build`, `makemigrations --check` and `check --deploy` all clean.

---

## Section D — phase cards (paste at the start of each phase)

```
PHASE 1 — Foundation & identity
Build: settings split, apps/common (envelope, errors, pagination, permissions, throttles),
custom User, register/verify/login/reset/logout, sessions + JWT, profile CRUD, the 15-step
resumable onboarding, Next.js shell (sidebar, topbar, mobile nav, dark mode), auth pages,
protected routes.
Prove: duplicate email → VALIDATION_ERROR; expired/single-use tokens rejected; 6th login in a
minute → 429; onboarding blocks completion with accurate missing[]; user A cannot PATCH user B
(404); role/plan not writable; account deletion anonymises PII.
Done when: no page shows an invented number, all unbuilt nav items are phase-labelled, and the
dashboard renders empty states that explain what to do.
```

```
PHASE 2 — Skills, gaps, readiness
Build: skill catalogue + seeds, StudentSkill with provenance, role matrix, career goal, the pure
gap analyser, the readiness engine with components/explanations/confidence, ReadinessSnapshot
with idempotent daily upsert, Skills/Gap/Readiness pages, and replace the dashboard placeholders
with real cards.
Prove: weights sum to 100; unmeasured components score 50 with status insufficient_data (never 0);
self-report discounted to 85%; improving a skill never lowers the score; snapshot is idempotent
per day; cross-student data is invisible; strongest/weakest are not the same component when two
or more are measured.
Done when: every number on screen is traceable to an explanation string, and a student with an
empty profile sees "not measured yet", not a low score.
```

```
PHASE 3 — Roadmap & daily execution
Build: deterministic roadmap skeleton from the gap analyser's ranked actions (AI may phrase, never
decide), roadmap UI by month/step, daily planner sized to daily_study_minutes, the "What should I
do now?" engine returning exactly 3 actions with reasons, Start/Complete/Skip/Reschedule events.
Prove: the same inputs always generate the same roadmap; daily task load never exceeds the
student's stated study time; skipping a task re-prioritises without inventing new data.
```

```
PHASE 4 — Academics
Build: subjects/units, assignments, exams, calendar, upcoming-deadlines widget, deterministic exam
planner (AI narrates only), academic urgency entering the priority engine, in-app notification
records.
```

```
PHASE 4.5 — MVP gate
Run the end-to-end script on a clean database: register → onboard → goal → skills → gaps →
roadmap → today's 3 actions → deadlines → mentor Q&A. Re-read every honesty rule. Fix what fails.
Get it in front of five real students before Phase 5.
```

```
PHASE 5 — Résumé        upload pipeline (validation, size/type), extraction, ATS + section +
                        keyword analysis, builder with templates, PDF export, ownership tests.
PHASE 6 — Jobs          ingestion from verified sources only, search/filters, match score,
                        application tracker + funnel stats.
PHASE 7 — Interview     text interview simulator, rubric evaluation, follow-ups, reports, the full
                        AI mentor with grounded citations, plus the practice/quiz + DSA track.
PHASE 8 — GitHub        OAuth + repo sync + role-relevance, project recommendations, portfolio.
PHASE 9 — Analytics     daily rollups, trends, restrained XP/badges/streaks, email digests, search.
PHASE 10 — Admin        admin panel + audit log, configurable weights/quotas/flags, plan display
                        (no payments), college/officer aggregate dashboards.
```

---

## Section E — the twelve bugs I hit, so you don't

Each of these cost real debugging time. They are specific to this stack.

1. **`next.config.ts` rewrites to `/api/:path*` break Django's `APPEND_SLASH`.** Use a catch-all
   route handler (`app/api/[...path]/route.ts`) that proxies server-side instead.
2. **`next dev` can fail to hydrate in restricted sandboxes.** Build and run `next start` for any
   browser test; do not debug the app when the problem is the dev server.
3. **A stale second Next server causes `ChunkLoadError`.** Recipe: stop all `next-server`
   processes, confirm the port is free, `rm -rf .next`, rebuild, start once.
4. **`pkill -f "manage.py runserver"` leaves the listener alive under `--noreload`.** Confirm with
   `pgrep` before rebinding the port.
5. **`document.cookie` cannot detect a session** (HttpOnly). Only the server is authoritative.
6. **`drf-spectacular` `envelope()` must receive a Serializer *class* or `None`, never an
   `OpenApiResponse`**, and inline serializer names must be unique — cache one class per label.
7. **Two serializers with the same class name collide in the OpenAPI components.** Rename one.
8. **`operationId` collides** for `/things/` and `/things/{slug}/`; set explicit `operation_id`s.
9. **Same-named enum choice sets across apps collide**; use `ENUM_NAME_OVERRIDES`.
10. **`captureOnCommitCallbacks(execute=True)`** is needed to assert `on_commit` side effects.
    **`cache.clear()` in `setUp`** or throttles leak between tests.
11. **Ranking "strongest" by weighted contribution** makes strongest and weakest identical when
    only one component is measured. Rank by the component's own score.
12. **A test that expects a low score when no skills are declared is wrong** — the honest answer is
    `insufficient_data` at the neutral prior. Fix the test, not the engine. Related: a 50/50
    fixture is *ambiguous* against a prior of 50; use asymmetric weights so the expectation is
    unambiguous.

---

## Section F — definition of done

A phase is not done until **all** of these are true:

- [ ] `python manage.py test apps` passes, on PostgreSQL, from an empty database.
- [ ] `python manage.py makemigrations --check --dry-run` reports no changes.
- [ ] `python manage.py check --deploy` (prod settings) reports no issues.
- [ ] `npx tsc --noEmit` and `next build` are clean.
- [ ] The API smoke script passes against the running stack.
- [ ] The browser smoke script passes at 390 / 820 / 1440 px with no console errors.
- [ ] No screen anywhere shows a number it cannot compute.
- [ ] Every visible control either works or is labelled with its phase.
- [ ] Keyboard-only traversal of the new screens works end to end.
- [ ] `docs/` is updated: the phase report, the API doc, the database doc.
- [ ] The repo is runnable from a clean checkout with the documented commands.

---

## Section G — tone of the product

Written for a 20-year-old in Kochi, not for a VC. Plain, specific, calm. No hype, no exclamation
marks in system messages, no "unlock your potential". When something is missing, say what is
missing and what adding it would do. When a number is provisional, say so in the same breath as
the number. Respect the student enough to tell them the truth about their gaps — that is the whole
product.
