# GO StudentOS Database Schema (Phase 1)

All tables use UTC timestamps, named indexes, named check constraints, and soft-delete for user-managed data.

## Tables

### `auth_users`
- `id`: `UUID` (PK)
- `email`: `VARCHAR(255)` (UNIQUE, LOWERCASE)
- `first_name`: `VARCHAR(100)`
- `last_name`: `VARCHAR(100)`
- `phone_number`: `VARCHAR(20)` (NULLABLE)
- `is_active`: `BOOLEAN` (DEFAULT TRUE)
- `is_email_verified`: `BOOLEAN` (DEFAULT FALSE)
- `email_verified_at`: `TIMESTAMPTZ` (NULLABLE)
- `role`: `VARCHAR(20)` (student/mentor/admin, DEFAULT 'student')
- `plan`: `VARCHAR(20)` (free/pro, DEFAULT 'free')
- `is_staff`: `BOOLEAN` (DEFAULT FALSE)
- `is_demo`: `BOOLEAN` (DEFAULT FALSE)
- `last_login_at`: `TIMESTAMPTZ` (NULLABLE)
- `last_login_ip`: `INET` (NULLABLE)
- `created_at`: `TIMESTAMPTZ`
- `updated_at`: `TIMESTAMPTZ`
- `deleted_at`: `TIMESTAMPTZ` (NULLABLE)
- **Constraints**: `chk_auth_users_email_lower`
- **Indexes**: `idx_users_email_active`, `idx_users_role`

### `auth_email_verification_tokens`
- `id`: `UUID` (PK)
- `user_id`: `UUID` (FK -> auth_users.id)
- `token_hash`: `VARCHAR(64)` (UNIQUE SHA-256)
- `expires_at`: `TIMESTAMPTZ` (24 hr)
- `used_at`: `TIMESTAMPTZ` (NULLABLE)
- `created_at`: `TIMESTAMPTZ`
- `updated_at`: `TIMESTAMPTZ`
- **Constraints**: `chk_verif_token_hash_len`

### `auth_password_reset_tokens`
- `id`: `UUID` (PK)
- `user_id`: `UUID` (FK -> auth_users.id)
- `token_hash`: `VARCHAR(64)` (UNIQUE SHA-256)
- `expires_at`: `TIMESTAMPTZ` (1 hr)
- `used_at`: `TIMESTAMPTZ` (NULLABLE)
- `created_at`: `TIMESTAMPTZ`
- `updated_at`: `TIMESTAMPTZ`
- **Constraints**: `chk_pw_reset_token_hash_len`

### `ref_colleges`
- `id`: `BIGINT` (PK)
- `name`: `VARCHAR(255)`
- `state`: `VARCHAR(100)`
- `city`: `VARCHAR(100)`
- `is_verified`: `BOOLEAN`
- `created_at`: `TIMESTAMPTZ`
- `updated_at`: `TIMESTAMPTZ`
- **Indexes**: `idx_ref_colleges_name`, `idx_ref_colleges_state`

### `student_profiles`
- `id`: `UUID` (PK)
- `user_id`: `UUID` (UNIQUE FK -> auth_users.id)
- `college_id`: `BIGINT` (NULLABLE FK -> ref_colleges.id)
- `college_name_override`: `VARCHAR(255)`
- `course`: `VARCHAR(100)`
- `branch`: `VARCHAR(100)`
- `current_year`: `SMALLINT`
- `current_semester`: `SMALLINT`
- `graduation_year`: `SMALLINT`
- `state`: `VARCHAR(100)`
- `city`: `VARCHAR(100)`
- `timezone`: `VARCHAR(50)` (DEFAULT 'Asia/Kolkata')
- `target_job_role_title`: `VARCHAR(100)`
- `target_salary_min`: `NUMERIC(12,2)`
- `target_salary_max`: `NUMERIC(12,2)`
- `currency`: `VARCHAR(3)` (DEFAULT 'INR')
- `preferred_work_mode`: `VARCHAR(20)` (remote/onsite/hybrid/any)
- `preferred_locations`: `JSONB`
- `daily_study_minutes`: `SMALLINT` (DEFAULT 60, CHECK 15-720)
- `github_username`: `VARCHAR(100)`
- `linkedin_url`: `VARCHAR(255)`
- `onboarding_step`: `SMALLINT` (DEFAULT 1)
- `onboarding_completed`: `BOOLEAN` (DEFAULT FALSE)
- `onboarding_completed_at`: `TIMESTAMPTZ` (NULLABLE)
- `onboarding_data`: `JSONB`
- `privacy_settings`: `JSONB`
- `notification_settings`: `JSONB`
- `locale`: `VARCHAR(10)` (DEFAULT 'en-IN')
- `created_at`: `TIMESTAMPTZ`
- `updated_at`: `TIMESTAMPTZ`
- `deleted_at`: `TIMESTAMPTZ` (NULLABLE)
- **Constraints**: `chk_profile_salary_range`, `chk_profile_study_minutes`
- **Indexes**: `idx_profile_onboarding`

### `student_educations`
- `id`: `UUID` (PK)
- `profile_id`: `UUID` (FK -> student_profiles.id)
- `institution_name`: `VARCHAR(255)`
- `degree`: `VARCHAR(100)`
- `field_of_study`: `VARCHAR(100)`
- `start_year`: `SMALLINT`
- `end_year`: `SMALLINT`
- `grade_cgpa`: `NUMERIC(4,2)`
- `is_current`: `BOOLEAN`
- `created_at`: `TIMESTAMPTZ`
- `updated_at`: `TIMESTAMPTZ`
- `deleted_at`: `TIMESTAMPTZ` (NULLABLE)
- **Indexes**: `idx_edu_profile_current`
