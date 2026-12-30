<p align="left">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/public/logos/logo-wordmark-dark.png">
    <img alt="GO StudentOS" src="frontend/public/logos/logo-wordmark-light.png" width="320">
  </picture>
</p>

# GO StudentOS 🚀

> **The Career Operating System for Indian College Students** (BCA, BSc CS, BTech, MCA).

GO StudentOS bridges the gap between academic curriculum and high-growth tech careers. Built with deterministic scoring engines, an ATS-friendly resume builder, grounded AI mentoring, technical interview simulators, and institutional cohort analytics for colleges and TPOs.

---

## 🌟 Core Pillars & Ground Rules

1. **Nothing Fake:** Zero hallucinated jobs, companies, test scores, or resume items. Unmeasured components default to neutral priors with explicit confidence indicators.
2. **Every Control Works:** No button theatre or dead-end controls. Everything is backed by active REST APIs.
3. **Numbers are Computed, Never Guessed:** Readiness scores, match percentages, and streak metrics are pure, deterministic, unit-tested functions.
4. **AI Never Writes to Database:** Large Language Models propose structured JSON; validated server-side logic handles all persistence.
5. **Privacy-Preserving Cohort Aggregation:** College TPO metrics aggregate cohort readiness and institutional skill gaps without compromising individual student PII.

---

## 🛠️ System Architecture

- **Backend:** Python 3.14, Django 5.x, Django REST Framework, SQLite / PostgreSQL, drf-spectacular (OpenAPI 3.0), JWT + Cookie Session Authentication.
- **Frontend:** Next.js 14 (App Router), TypeScript, Tailwind CSS, Lucide Icons, Accessible Radix/Custom UI components.
- **Scoring & Engines:**
  - Pure Python deterministic gap analysis & readiness engine (`apps.careers.scoring`).
  - Milestone roadmap & action generator (`apps.roadmap.engine`).
  - ATS resume scanner & role target optimizer (`apps.resumes.analyzer`).
  - Deterministic rubric-based interview evaluation (`apps.interviews.evaluator`).
  - GitHub portfolio analyzer & unclosed skill project blueprints (`apps.github_portfolio.analyzer`).
  - Daily rollups, velocity pacing & streak engine (`apps.analytics.engine`).
  - Privacy-preserving cohort quartile distributions & institutional skill gaps (`apps.institutional.aggregators`).

---

## 📂 Completed Phases & Capabilities

| Phase | Subsystem | Key Capabilities |
| :--- | :--- | :--- |
| **Phase 1** | **Foundation & Identity** | Custom user model, JWT + sessions, 15-step resumable onboarding, shell navigation. |
| **Phase 2** | **Skills, Gaps & Readiness** | Evaluated skill matrix, provenance tags, role gap analysis, deterministic readiness score. |
| **Phase 3** | **Roadmap & Execution** | Deterministic milestones, "What should I do now?" engine (30/60/90m action windows). |
| **Phase 4** | **Academics & Exam Planner** | Semester units, exams, assignments, revision planner, and unified urgency deadlines. |
| **Phase 4.5** | **MVP Gate** | 11-rule automated honesty contract audit passing with zero violations. |
| **Phase 5** | **Resume Builder & ATS** | ATS score calculator, target role optimization, bullet formatting, PDF export. |
| **Phase 7** | **Interview & Grounded AI** | Rubric interview simulator, DSA judge with seeded challenges, grounded AI mentor. |
| **Phase 8** | **GitHub Portfolio Hub** | Repository analysis (README, skills, rigour), role alignment, grounded project blueprints. |
| **Phase 9** | **Velocity & Analytics** | Daily rollups, consecutive multi-day streaks, 7d/30d velocity pacing, 30-day activity matrix. |
| **Phase 10** | **College & TPO Hub** | Cohort readiness quartiles (0-25, 26-50, 51-75, 76-100%), institutional skill gaps, campus drives. |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+ & npm
- Git

### 1. Backend Setup
```bash
# Navigate to backend directory
cd backend

# Install dependencies (or activate your virtual environment)
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Start the Django development server
python manage.py runserver 127.0.0.1:8000
```
- Backend API: `http://127.0.0.1:8000/api/v1/`
- Swagger UI / OpenAPI docs: `http://127.0.0.1:8000/api/schema/swagger-ui/`

### 2. Frontend Setup
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start Next.js development server
npm run dev
```
- Open browser at `http://localhost:3000`

---

## 🧪 Testing & Verification

### Unit Test Suite
```bash
python backend/manage.py test apps apps.scoring.tests
```
> **60 / 60 tests passing (100%)**

### Master Live End-to-End Smoke Test Suite
```bash
python tests/api/run_live_smoke.py
```
> **71 / 71 live assertions passing across all phases (Phase 2 through 10 + MVP Gate)**

### Next.js Production Build
```bash
cd frontend && npm run build
```
> **22 / 22 static and dynamic routes compiled successfully with 0 errors**

---

## 📄 License
MIT License. Built for Indian college students.
