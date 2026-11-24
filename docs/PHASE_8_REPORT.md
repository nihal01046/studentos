# StudentOS — Phase 8 Report: GitHub Portfolio & Code Analysis

## 1. Goal
Build the GitHub portfolio integration, repository codebase analysis, role relevance scoring, and deterministic project recommendations.
- Deterministic 0-100 role relevance scoring based on documentation completeness, target role skill alignment, and engineering rigour signals (zero LLM guessing).
- Interactive repository showcase with featured repository toggling (weighted double in overall portfolio score).
- Gap-closing project blueprint recommendations deterministically generated from unclosed skill gaps for the student's target role.
- Loop closure: Feeding the verified GitHub portfolio score into the 8-component readiness engine (`github` component) moving it from `insufficient_data` to `measured`.

---

## 2. Architecture
- **Backend App**: `apps.github_portfolio`
- **Models**:
  - `GitHubProfile`: Tracks connected GitHub username, profile URL, public repositories count, total stars earned, top languages, overall relevance score (0-100), and sync timestamps.
  - `GitHubRepository`: Stores repository name, full name, URL, description, primary language, stars, forks, README existence, test suite detection, commit counts, topics, role relevance score, and score breakdown.
- **Scoring Engine**:
  - `apps.github_portfolio.analyzer.compute_repository_relevance`: Pure deterministic scoring:
    - Documentation (Max 25 pts): README existence (15 pts) + description length (10 pts).
    - Skill Alignment (Max 40 pts): Exact matching of repository language and topics against target role required skills.
    - Engineering Rigour (Max 35 pts): Test suite configured (15 pts) + commit volume (10 pts) + stars/forks community validation (10 pts).
  - `compute_overall_github_score`: Weighted average where featured repositories count double.
  - `generate_project_recommendations`: Deterministically produces actionable project specifications directly targeting unclosed student skill gaps.
- **Readiness Integration**:
  - `apps.careers.selectors.get_readiness_for_profile`: Wires `github` component directly to `GitHubProfile.overall_relevance_score` when synced.

---

## 3. Files Created & Modified
- `backend/apps/github_portfolio/models.py`: Data models with soft deletes, indexing, and UTC timestamps.
- `backend/apps/github_portfolio/analyzer.py`: Pure deterministic scoring and recommendation engine.
- `backend/apps/github_portfolio/serializers.py`: DRF serializers for profiles, repositories, sync inputs, and featured toggles.
- `backend/apps/github_portfolio/views.py`: REST API endpoints for profile, sync, repositories, and recommendations.
- `backend/apps/github_portfolio/urls.py`: URL routing under `api/v1/github/`.
- `backend/apps/github_portfolio/tests.py`: Unit and API integration tests.
- `backend/apps/github_portfolio/migrations/0001_initial.py`: Database migration.
- `backend/apps/careers/selectors.py`: Wired `github` component to real `GitHubProfile` scores.
- `frontend/src/app/(main)/github/page.tsx`: Unified Next.js UI with repository browser, rubric breakdown inspector, and gap-closing project recommendations.
- `frontend/src/lib/constants.ts`: Marked `GitHub Portfolio` as `isBuilt: true, phase: 8`.
- `tests/api/smoke_phase8.py`: Live HTTP smoke test script with 7 comprehensive checks.
- `tests/api/run_live_smoke.py`: Updated master live smoke runner.

---

## 4. Key Implementation Decisions
1. **Deterministic Scoring (Ground Rule 3)**: Repository relevance scores (0-100) are computed strictly through pure rule-based evaluation of documentation, skill matches against target role requirements, and engineering signals. Zero LLM guessing.
2. **Honesty & Empty States (Ground Rule 1)**: If no profile is connected, the UI displays a clean empty state. Never fake repos or hallucinated star counts.
3. **Closed Readiness Loop**: When a student syncs their GitHub profile, the readiness engine's `github` component transitions from `insufficient_data` to `measured` with their actual computed relevance score.

---

## 5. Database Changes
- Migration: `github_portfolio.0001_initial` applied cleanly.
- Tables: `github_profiles`, `github_repositories`.
- Indexes on `student`, `username`, `is_featured`, and `role_relevance_score`.

---

## 6. API Changes
- `GET /api/v1/github/profile/`: Get student's connected GitHub profile and summary.
- `DELETE /api/v1/github/profile/`: Disconnect profile and soft-delete synced data.
- `POST /api/v1/github/sync/`: Sync repositories and compute deterministic role relevance scores.
- `GET /api/v1/github/repositories/`: List synced repositories ordered by featured status and score.
- `PATCH /api/v1/github/repositories/<id>/`: Toggle featured status and recalculate weighted overall score.
- `GET /api/v1/github/recommendations/`: Retrieve gap-closing project recommendations for target role.

---

## 7. Frontend Changes
- Created `frontend/src/app/(main)/github/page.tsx` responsive across 390px, 820px, 1440px:
  - **Overview Banner**: Avatar, username, language tags, repo count, stars count, and overall role relevance score.
  - **Repository Analysis Tab**: Repository cards with external GitHub links, match percentage, and an interactive inspector displaying rubric points (README, skills, rigour) and matched skills.
  - **Project Recommendations Tab**: Actionable project blueprints targeting unclosed student skill gaps with difficulty, suggested tech stack, and key deliverables.

---

## 8. Testing & Real Pass Counts
- **Django Unit Tests**: 49/49 passed (`python manage.py test apps apps.scoring.tests`).
- **Master Live Smoke Suite** (`python tests/api/run_live_smoke.py`):
  - Phase 2: 9/9 passed.
  - Phase 3: 8/8 passed.
  - Phase 4: 7/7 passed.
  - Phase 4.5 MVP Gate: 11/11 passed.
  - Phase 5 & 6: 7/7 passed.
  - Phase 7: 8/8 passed.
  - Phase 8: 7/7 passed.
  - **Total Live API Smoke Assertions: 57/57 passing cleanly.**
- **Frontend Build**: `npm run build` compiled 20 routes successfully with zero TypeScript or webpack errors.

---

## 9. Verification
- Verified initial empty state when unconnected (`connected: False`).
- Verified repository sync and deterministic rubric scoring (README 25/25, Skills 40/40, Rigour 35/35 -> 100%).
- Verified featured toggle on repository recalculating overall profile relevance score.
- Verified project recommendations directly derived from student's active gaps (e.g. SQL, Python).
- Verified Readiness engine incorporates GitHub score into overall readiness score.

---

## 10. Next Step
Proceed to **Phase 9: Analytics & Velocity** (Daily rollups, study/task completion streaks, velocity trends, placement readiness signals).
