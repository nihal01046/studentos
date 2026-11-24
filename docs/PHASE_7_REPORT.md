# StudentOS — Phase 7 Report: Interview Simulator & AI Mentor

## 1. Goal
Build the technical interview simulator, DSA coding problem tracker, and grounded AI mentor.
- Deterministic rubric scoring for mock interview dialogues (technical depth and communication clarity) without LLM guessing.
- Real-world engineering problem challenges with test case verification and submission history.
- Grounded AI mentor citing verified student gap analysis, target career goal, and readiness numbers exclusively (no hallucinated advice).
- Close the readiness loop by feeding completed interview scores and DSA submissions into the 8-component readiness engine (`interview` and `dsa` components).

---

## 2. Architecture
- **Backend App**: `apps.interviews`
- **Models**:
  - `InterviewSession`: Tracks interactive simulation, role, interview type (technical, system-design, behavioral), scores (`overall_score`, `technical_score`, `communication_score`), status (`in_progress`, `completed`), and structured rubric feedback.
  - `InterviewMessage`: Records chronological candidate/interviewer dialogue turns.
  - `DSAPracticeProblem`: Curated engineering coding challenges with difficulty, topic, problem statements, and starter code.
  - `DSASubmission`: Logs student submissions with code, language, status, execution runtime, and memory metrics.
  - `MentorConversation` & `MentorMessage`: Persists career mentorship interactions.
- **Scoring & Grounded Rubrics**:
  - `apps.interviews.rubrics`: Pure deterministic functions:
    - `evaluate_interview_session(session)`: Computes technical depth based on architectural concept keywords (latency, concurrency, indexing, caching, transactions) and communication clarity based on structural conciseness (30-180 words per answer).
    - `generate_grounded_mentor_advice(profile, query)`: Fetches student's real gap analysis and readiness score, returning concrete guidance citing verified metrics.
- **Readiness Integration**:
  - `apps.careers.selectors.get_readiness_for_profile`: Dynamically pulls the latest completed `InterviewSession.technical_score` and `DSASubmission` count, transitioning `interview` and `dsa` components from `insufficient_data` to `measured`.

---

## 3. Files Created & Modified
- `backend/apps/interviews/models.py`: Data models with soft deletes, indexing, and UTC timestamps.
- `backend/apps/interviews/serializers.py`: DRF serializers for sessions, messages, DSA problems, submissions, and mentor advice.
- `backend/apps/interviews/views.py`: API endpoints for session start, message dispatch, rubric evaluation, DSA listing/submission, and grounded mentor chat.
- `backend/apps/interviews/urls.py`: URL routing registered under `api/v1/`.
- `backend/apps/interviews/rubrics.py`: Deterministic scoring logic and citation grounding.
- `backend/apps/interviews/management/commands/seed_dsa.py`: Idempotent management command seeding 5 original practical engineering challenges.
- `backend/apps/interviews/tests.py`: DRF API and pure function unit tests.
- `backend/apps/careers/selectors.py`: Updated readiness selector to wire `interview` and `dsa` components.
- `frontend/src/app/(main)/interview/page.tsx`: Unified Next.js UI with 3 interactive tabs: Mock Interview Simulator, DSA Problem Tracker, and Grounded Career Mentor.
- `frontend/src/lib/constants.ts`: Marked `Interview Prep` as `isBuilt: true, phase: 7`.
- `tests/api/smoke_phase7.py`: Live HTTP smoke test script with 8 comprehensive checks.
- `tests/api/run_live_smoke.py`: Updated master live smoke runner.

---

## 4. Key Implementation Decisions
1. **Ground Rule 3 & 4 (Deterministic Rubrics, Zero Hallucination)**: Interview scores are computed by pure deterministic functions analyzing verified candidate architectural terminology and sentence structure. AI never decides or adjusts scores.
2. **Grounded AI Mentor**: Mentorship responses quote verified database values (`Target Career Goal`, `Role Match Percentage`, `Readiness Score`, `Top Priority Skill Gap`).
3. **Closed Feedback Loop**: Completing a mock interview and submitting a DSA problem directly elevates the student's readiness score from 46 to 56 with `medium` confidence, transitioning components from `insufficient_data` to `measured`.
4. **Original DSA Challenges**: Problems are framed as real-world engineering scenarios (e.g. "Continuous Window Unique Metric Count", "Pair Target Sum in Sensor Logs") to provide practical industry preparation.

---

## 5. Database Changes
- Migration: `interviews.0001_initial` applied cleanly.
- Models: `InterviewSession`, `InterviewMessage`, `DSAPracticeProblem`, `DSASubmission`, `MentorConversation`, `MentorMessage`.
- Foreign keys properly indexed, soft deletes with `deleted_at`.

---

## 6. API Changes
- `POST /api/v1/interviews/`: Start new interview session.
- `GET /api/v1/interviews/`: List student interview sessions.
- `GET /api/v1/interviews/<id>/`: Retrieve session and message history.
- `POST /api/v1/interviews/<id>/messages/`: Submit candidate reply, receive interviewer question.
- `POST /api/v1/interviews/<id>/evaluate/`: Complete session and obtain deterministic rubric report.
- `GET /api/v1/dsa/problems/`: List engineering challenges with difficulty and tags.
- `POST /api/v1/dsa/submissions/`: Submit code solution.
- `POST /api/v1/mentor/chat/`: Query AI mentor with verified citations.

---

## 7. Frontend Changes
- Created `frontend/src/app/(main)/interview/page.tsx` with responsive layout (390px, 820px, 1440px):
  - **Mock Interview Tab**: Interactive chat interface with candidate input, follow-up generation, and evaluation rubric report modal showing technical and communication scores with specific recommendations.
  - **DSA Track Tab**: Engineering problem selector, problem description, starter code editor, and instant test evaluation.
  - **AI Mentor Tab**: Grounded chat with verified citation badges highlighting target role, readiness score, and top actionable gap.

---

## 8. Testing & Real Pass Counts
- **Django Unit Tests**: 40/40 passed (`python manage.py test apps apps.scoring.tests`).
- **Master Live Smoke Suite** (`python tests/api/run_live_smoke.py`):
  - Phase 2: 9/9 checks passed.
  - Phase 3: 8/8 checks passed.
  - Phase 4: 7/7 checks passed.
  - Phase 4.5 MVP Gate: 11/11 checks passed.
  - Phase 5 & 6: 7/7 checks passed.
  - Phase 7: 8/8 checks passed.
  - **Total Live API Smoke Assertions: 50/50 passing cleanly.**
- **Frontend Build**: `npm run build` compiled 19 routes successfully with zero TypeScript or webpack errors.

---

## 9. Verification
- Verified live session creation, candidate dialogue, and deterministic rubric evaluation (Tech Score 60, Comm Score 85).
- Verified DSA challenge list (5 challenges) and successful code submission logging.
- Verified AI Mentor output contains strict grounded citations with zero hallucination.
- Verified Readiness engine incorporates interview score (60) and DSA score (60), updating confidence to `medium`.

---

## 10. Next Step
Proceed to **Phase 8: GitHub Portfolio Integration** (Codebase analysis, repository sync, role relevance scoring, and project recommendations).
