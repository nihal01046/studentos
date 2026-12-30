# GO StudentOS API Documentation (Phase 1)

Base URL: `/api/v1`

## Response Envelope

All API endpoints strictly follow the standard response envelope.

### Success Response
```json
{
  "success": true,
  "data": { ... },
  "message": "Operation completed successfully"
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human readable summary",
    "details": {
      "field": ["specific reason"]
    }
  }
}
```

### Error Codes
- `400`: `VALIDATION_ERROR`
- `401`: `NOT_AUTHENTICATED`
- `403`: `PERMISSION_DENIED`
- `404`: `NOT_FOUND`
- `409`: `CONFLICT`
- `429`: `RATE_LIMITED`
- `500`: `INTERNAL_ERROR`

---

## Endpoints

### Authentication (`/api/v1/auth/`)
- `GET /csrf/` — Sets and returns CSRF cookie and token.
- `POST /register/` — Create new student account. Throttled at 5/min.
- `POST /verify-email/` — Single-use verification token (SHA-256 hash).
- `POST /resend-verification/` — Resend verification token (anti-enumeration).
- `POST /login/` — Authenticates user, sets HttpOnly session cookie. 6th attempt in 1 min returns 429.
- `POST /logout/` — Ends current session.
- `GET /me/` — Retrieve authenticated user.
- `PATCH /me/` — Update user names. `role`, `plan`, and `is_staff` are ignored.
- `POST /password/forgot/` — Always returns 202 regardless of whether email exists.
- `POST /password/reset/` — Single-use reset token (1 hr expiry).
- `POST /password/change/` — Updates password, preserves current session, terminates other sessions.
- `DELETE /account/` — Requires password + typed `DELETE`. Anonymises PII and revokes sessions.
- `POST /token/` — JWT access/refresh token pair.
- `POST /token/refresh/` — Refresh access token.

### Student Profile & Onboarding (`/api/v1/profile/`)
- `GET /` — Fetch current authenticated user's profile.
- `PATCH /` — Update profile fields.
- `PATCH /{profile_id}/` — Attempting to update another user's profile returns 404.
- `GET /preferences/` — Get privacy and notification settings.
- `PATCH /preferences/` — Update privacy and notification settings.
- `GET /onboarding/` — Returns current step, completed steps, missing required steps, and 15-step metadata.
- `POST /onboarding/step/` — Save data for step N (1-15).
- `POST /onboarding/complete/` — Finalize onboarding. Fails if required steps are incomplete, returning exact missing step numbers and titles.
- `GET /reference/skills/` — List curated skills.
- `GET /reference/roles/` — List curated career roles.
- `GET /reference/colleges/?q=` — Search verified colleges.
