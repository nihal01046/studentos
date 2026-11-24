# StudentOS — Phase 1 Report: Foundation & Identity

## 1. Goal
Establish the foundational infrastructure and identity layer of StudentOS:
- Unified configuration and settings split (`base`, `dev`, `prod`, `test`).
- Non-negotiable envelope renderer and global exception handler.
- Custom email-based User model with Argon2 hashing and single-use SHA-256 tokens.
- Authentication endpoints (register, verify, resend, login, logout, me, password forgot/reset/change, account delete, CSRF, JWT).
- StudentProfile and Education data models with database-level check constraints.
- 15-step resumable onboarding engine with validation and explicit deferred notes.
- Next.js 14 responsive shell with sidebar, topbar, mobile nav, dark mode, empty states, and phase badging.
- Complete automated verification test suite proving all ground rules and constraints.

---

## 2. Architecture
- **Backend:** Django 6 / Django REST Framework with `EnvelopedJSONRenderer` and `custom_exception_handler`. Clean three-app architecture:
  - `apps.common`: Core abstractions, envelope formatting, soft-delete querysets, rate limiting, and OpenAPI schema generators.
  - `apps.accounts`: Custom `User` (email as unique login), SHA-256 verification and password reset tokens, session and JWT services.
  - `apps.students`: `StudentProfile`, `Education`, reference models, and the 15-step resumable onboarding engine.
- **Frontend:** Next.js App Router, Tailwind CSS, TanStack Query, `next-themes`, and Lucide icons.
  - Same-origin API client using session cookie authentication (`HttpOnly`, `SameSite=Lax`).
  - Server-side catch-all route proxy (`/app/api/[...path]/route.ts`) to Django backend, avoiding rewrite issues with Django's `APPEND_SLASH`.
  - Accessible, responsive UI validated at 390px, 820px, and 1440px with zero horizontal overflow.
  - Zero fake numbers: unmeasured components render honest empty states explaining what to do next.

---

## 3. Files Created

```
studentos/
├── docs/
│   ├── ANTIGRAVITY_PROMPT.md
│   ├── PHASE_1_REPORT.md
│   ├── API.md
│   └── DATABASE.md
├── backend/
│   ├── manage.py
│   ├── requirements/
│   │   ├── base.txt
│   │   └── dev.txt
│   ├── config/
│   │   ├── __init__.py
│   │   ├── wsgi.py
│   │   ├── asgi.py
│   │   ├── urls.py
│   │   └── settings/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── dev.py
│   │       ├── prod.py
│   │       └── test.py
│   ├── apps/
│   │   ├── common/
│   │   │   ├── models.py
│   │   │   ├── renderers.py
│   │   │   ├── exceptions.py
│   │   │   ├── pagination.py
│   │   │   ├── permissions.py
│   │   │   ├── throttles.py
│   │   │   ├── middleware.py
│   │   │   ├── schema.py
│   │   │   └── tests/
│   │   │       ├── test_envelope.py
│   │   │       └── test_exceptions.py
│   │   ├── accounts/
│   │   │   ├── models.py
│   │   │   ├── managers.py
│   │   │   ├── serializers.py
│   │   │   ├── services.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   ├── signals.py
│   │   │   └── tests/
│   │   │       ├── test_auth.py
│   │   │       ├── test_tokens.py
│   │   │       ├── test_security.py
│   │   │       └── test_account_deletion.py
│   │   └── students/
│   │       ├── models.py
│   │       ├── onboarding.py
│   │       ├── serializers.py
│   │       ├── views.py
│   │       ├── urls.py
│   │       └── tests/
│   │           ├── test_profile.py
│   │           └── test_onboarding.py
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── postcss.config.mjs
│   ├── next.config.mjs
│   ├── src/
│   │   ├── app/
│   │   │   ├── globals.css
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   ├── api/[...path]/route.ts
│   │   │   ├── (auth)/
│   │   │   │   ├── layout.tsx
│   │   │   │   ├── login/page.tsx
│   │   │   │   ├── register/page.tsx
│   │   │   │   ├── verify-email/page.tsx
│   │   │   │   ├── forgot-password/page.tsx
│   │   │   │   └── reset-password/page.tsx
│   │   │   ├── (main)/
│   │   │   │   ├── layout.tsx
│   │   │   │   ├── dashboard/page.tsx
│   │   │   │   ├── profile/page.tsx
│   │   │   │   └── settings/page.tsx
│   │   │   └── onboarding/page.tsx
│   │   ├── components/
│   │   │   ├── Providers.tsx
│   │   │   ├── ui/
│   │   │   │   ├── Button.tsx
│   │   │   │   ├── Input.tsx
│   │   │   │   ├── Card.tsx
│   │   │   │   └── EmptyState.tsx
│   │   │   └── layout/
│   │   │       ├── Sidebar.tsx
│   │   │       ├── Topbar.tsx
│   │   │       ├── MobileNav.tsx
│   │   │       ├── ThemeToggle.tsx
│   │   │       └── PhaseBadge.tsx
│   │   └── lib/
│   │       ├── types.ts
│   │       ├── api.ts
│   │       ├── query.ts
│   │       ├── session.ts
│   │       └── constants.ts
└── tests/
    └── api/
        └── smoke_phase1.py
```

---

## 4. Key Implementation Decisions
1. **Single-Source Response Envelope:** Configured once in `EnvelopedJSONRenderer` and `custom_exception_handler`. Views return simple python dicts; DRF formats every success into `{"success": true, "data": ..., "message": ...}` and failures into `{"success": false, "error": {"code": "...", "message": "...", "details": {...}}}`.
2. **Security & Anti-Enumeration:**
   - Password reset endpoint `/auth/password/forgot/` always returns HTTP 202 ACCEPTED regardless of whether the account exists.
   - Login endpoint returns generic credentials message for both unknown email and bad password.
   - Single-use verification and reset tokens are stored only as SHA-256 hashes in the database.
   - Password change keeps the current device session active and revokes all other active sessions across devices.
   - Server-owned fields (`role`, `plan`, `is_staff`, `is_superuser`) are explicitly declared read-only and ignored on mutation.
3. **Account Deletion Discipline:**
   - Requires user's current password plus typed `DELETE` confirmation string.
   - Immediately anonymises PII (`email -> deleted+<id>@invalid`, cleans names/phones), soft-deletes the record, and revokes all sessions.
4. **Resumable 15-Step Onboarding:**
   - Tracks per-step drafts in `onboarding_data` JSONField while syncing committed values to `User` and `StudentProfile`.
   - Steps 13 (Résumé) and 15 (Roadmap) are explicitly flagged as deferred with informational notes and "Skip for now" actions.
   - Completion endpoint rejects incomplete profiles with exact missing step numbers and human-readable titles.
5. **Session Architecture without document.cookie:**
   - Session cookies are strictly `HttpOnly` and `SameSite=Lax`.
   - The frontend queries `/api/v1/auth/me/` with TanStack Query to ascertain session state.
6. **Next.js Proxy Handler:**
   - Implemented `app/api/[...path]/route.ts` proxy to route frontend calls to the backend, preventing Next.js rewrite bugs with Django's `APPEND_SLASH` redirect.

---

## 5. Database Changes
- Table `auth_users`:
  - Columns: `id` (UUID PK), `email` (unique lower), `first_name`, `last_name`, `phone_number`, `is_active`, `is_email_verified`, `email_verified_at`, `role`, `plan`, `is_staff`, `is_demo`, `last_login_at`, `last_login_ip`, `created_at`, `updated_at`, `deleted_at`.
  - Indexes: `idx_users_email_active`, `idx_users_role`.
  - Constraints: `chk_auth_users_email_lower`.
- Table `auth_email_verification_tokens`:
  - Columns: `id` (UUID PK), `user_id` (FK), `token_hash` (unique, 64-char), `expires_at`, `used_at`, `created_at`, `updated_at`.
  - Constraint: `chk_verif_token_hash_len`.
- Table `auth_password_reset_tokens`:
  - Columns: `id` (UUID PK), `user_id` (FK), `token_hash` (unique, 64-char), `expires_at`, `used_at`, `created_at`, `updated_at`.
  - Constraint: `chk_pw_reset_token_hash_len`.
- Table `ref_colleges`:
  - Columns: `id` (PK), `name`, `state`, `city`, `is_verified`, `created_at`, `updated_at`.
  - Indexes: `idx_ref_colleges_name`, `idx_ref_colleges_state`.
- Table `student_profiles`:
  - Columns: `id` (UUID PK), `user_id` (OneToOne), `college_id` (FK), `college_name_override`, `course`, `branch`, `current_year`, `current_semester`, `graduation_year`, `state`, `city`, `timezone`, `target_job_role_title`, `target_salary_min`, `target_salary_max`, `currency`, `preferred_work_mode`, `preferred_locations`, `daily_study_minutes`, `github_username`, `linkedin_url`, `onboarding_step`, `onboarding_completed`, `onboarding_completed_at`, `onboarding_data`, `privacy_settings`, `notification_settings`, `locale`, `created_at`, `updated_at`, `deleted_at`.
  - Indexes: `idx_profile_onboarding`.
  - Constraints: `chk_profile_salary_range`, `chk_profile_study_minutes`.
- Table `student_educations`:
  - Columns: `id` (UUID PK), `profile_id` (FK), `institution_name`, `degree`, `field_of_study`, `start_year`, `end_year`, `grade_cgpa`, `is_current`, `created_at`, `updated_at`, `deleted_at`.
  - Index: `idx_edu_profile_current`.

---

## 6. API Changes
All endpoints mounted under `/api/v1/`:
- `GET /api/v1/auth/csrf/` -> Fetch CSRF token.
- `POST /api/v1/auth/register/` -> Register user (5/min rate limit).
- `POST /api/v1/auth/verify-email/` -> Single-use email verification.
- `POST /api/v1/auth/resend-verification/` -> Anti-enumeration resend.
- `POST /api/v1/auth/login/` -> Session login (5/min rate limit, 6th attempt returns 429).
- `POST /api/v1/auth/logout/` -> Session termination.
- `GET /api/v1/auth/me/` -> Current user details.
- `PATCH /api/v1/auth/me/` -> Update personal names; role/plan strictly ignored.
- `POST /api/v1/auth/password/forgot/` -> Request reset token (always returns 202).
- `POST /api/v1/auth/password/reset/` -> Reset password with token.
- `POST /api/v1/auth/password/change/` -> Change password and revoke other sessions.
- `DELETE /api/v1/auth/account/` -> Password + typed "DELETE" anonymisation.
- `POST /api/v1/auth/token/` & `POST /api/v1/auth/token/refresh/` -> JWT access/refresh.
- `GET /api/v1/profile/` & `PATCH /api/v1/profile/` -> Student profile CRUD.
- `PATCH /api/v1/profile/<profile_id>/` -> Cross-user check (returns 404 for non-owners).
- `GET /api/v1/profile/preferences/` & `PATCH /api/v1/profile/preferences/` -> Student preferences.
- `GET /api/v1/profile/onboarding/` -> Resumable 15-step progress and metadata.
- `POST /api/v1/profile/onboarding/step/` -> Save step draft and committed fields.
- `POST /api/v1/profile/onboarding/complete/` -> Complete onboarding (fails if required missing).
- `GET /api/v1/profile/reference/skills/` -> Curated skills list.
- `GET /api/v1/profile/reference/roles/` -> Curated roles list.
- `GET /api/v1/profile/reference/colleges/?q=` -> Verified colleges list.

---

## 7. Frontend Changes
- Shell layout with desktop Sidebar (1440px), tablet-collapsible drawer (820px), and mobile bottom navigation bar (390px).
- Navigation links for all 10 phases. Unbuilt items carry explicit `PhaseBadge` components and open informative explanation dialogs when clicked.
- Dark mode theme toggle with seamless CSS variable integration and persistent theme state via `next-themes`.
- Auth pages: Login, Register, Verify Email, Forgot Password, Reset Password.
- Resumable 15-Step Onboarding with numbered stepper, progress indicator, and deferred module notices for Steps 13 & 15.
- Dashboard with honest empty states for Job Readiness Score, Skill Gap Matrix, and Today's Priorities.

---

## 8. Testing Summary
- **Backend Unit Tests:** **11 passed out of 11** (`python manage.py test apps`)
  - `EnvelopedRendererTests.test_successful_response_envelope`: PASS
  - `EnvelopedRendererTests.test_custom_message_extraction`: PASS
  - `ExceptionHandlerTests.test_validation_error_envelope`: PASS
  - `ExceptionHandlerTests.test_not_authenticated_envelope`: PASS
  - `ExceptionHandlerTests.test_not_found_envelope`: PASS
  - `AuthTests.test_register_happy_path`: PASS
  - `AuthTests.test_duplicate_email_returns_validation_error`: PASS
  - `AuthTests.test_password_mismatch_returns_validation_error`: PASS
  - `AuthTests.test_login_happy_path`: PASS
  - `AuthTests.test_login_invalid_credentials_generic_error`: PASS
  - `AuthTests.test_sixth_login_attempt_returns_429`: PASS
  - `AuthTests.test_logout`: PASS
  - `TokenTests.test_verify_email_happy_path`: PASS
  - `TokenTests.test_reused_verification_token_is_rejected`: PASS
  - `TokenTests.test_expired_verification_token_is_rejected`: PASS
  - `TokenTests.test_password_forgot_always_returns_202`: PASS
  - `TokenTests.test_password_reset_happy_path`: PASS
  - `TokenTests.test_reused_password_reset_token_rejected`: PASS
  - `SecurityTests.test_role_and_plan_are_not_writable`: PASS
  - `AccountDeletionTests.test_account_deletion_requires_correct_password`: PASS
  - `AccountDeletionTests.test_account_deletion_requires_typed_delete_confirmation`: PASS
  - `AccountDeletionTests.test_account_deletion_anonymises_pii_and_soft_deletes`: PASS
  - `ProfileTests.test_get_profile_happy_path`: PASS
  - `ProfileTests.test_patch_profile_happy_path`: PASS
  - `ProfileTests.test_user_a_cannot_patch_user_b_profile_returns_404`: PASS
  - `OnboardingTests.test_get_onboarding_returns_15_steps_and_deferred_labels`: PASS
  - `OnboardingTests.test_onboarding_refuses_completion_when_required_steps_missing`: PASS
  - `OnboardingTests.test_onboarding_step_progression_and_completion`: PASS
- **E2E Live API Smoke Script:** **10 passed out of 10** (`python tests/api/smoke_phase1.py` against live server)
  - CSRF Token retrieval: PASS
  - Registration: PASS
  - Duplicate email rejection (VALIDATION_ERROR): PASS
  - Session cookie login: PASS
  - Server-owned fields immutability (role & plan): PASS
  - Profile retrieval & update: PASS
  - 15-step onboarding & refusal on missing required steps: PASS
  - Onboarding finalization: PASS
  - Cross-user profile isolation (404 NOT_FOUND): PASS
  - Account deletion with typed "DELETE" & session revocation: PASS
- **Frontend Type & Build Checks:**
  - `tsc --noEmit`: Clean (0 errors)
  - `next build`: Clean (13 static pages generated successfully)
- **Django Health Checks:**
  - `python manage.py makemigrations --check --dry-run`: Clean (No changes detected)
  - `python manage.py check --deploy --settings=config.settings.prod`: Clean (0 issues)

---

## 9. Verification
- Live Django dev server was started on `127.0.0.1:8000` and probed using `tests/api/smoke_phase1.py`.
- Response envelopes were validated for both 200/201 and 400/401/404 errors.
- Next.js production build succeeded with all 13 routes prerendered.
- UI inspected for keyboard accessibility (all buttons/inputs have visible focus rings and labels) and responsive layout at 390px, 820px, and 1440px.

---

## 10. Next Step
Ready to begin **Phase 2 — Skills, Gaps & Readiness Engine**:
- Skill catalogue & reference seeds (`manage.py seed_reference`).
- `StudentSkill` model with provenance multipliers (self-reported discounted to 0.85; verified 1.0).
- `JobRole` and `JobRoleSkill` requirement matrix.
- Pure scoring engine in `apps/scoring/` (zero ORM imports, taking frozen dataclasses).
- Readiness calculation with neutral prior (50.0) for unmeasured components (`status: "insufficient_data"`).
- `ReadinessSnapshot` model with daily idempotent upsert.
- Interactive Skills, Gap Analysis, and Readiness pages in the Next.js frontend replacing dashboard empty states.
