# GO StudentOS Production Deployment Checklist

## 1. PostgreSQL & Environment Secrets
Configure secrets exclusively via environment variables or a secret manager (never commit `.env`):
- `DJANGO_SETTINGS_MODULE=config.settings.prod`
- `DJANGO_SECRET_KEY` (strong random 50+ char key; `prod.py` refuses default keys)
- `DATABASE_URL` (PostgreSQL DSN, e.g. `postgresql://user:pass@host:5432/studentos`)
- `ALLOWED_HOSTS` (comma-separated domains, e.g. `studentos.in,api.studentos.in`)
- `FRONTEND_URL` (public HTTPS origin, e.g. `https://studentos.in`)

## 2. Transactional Email (Verification & Password Resets)
Configure verified SMTP credentials + SPF/DKIM/DMARC records:
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS=True`
- `DEFAULT_FROM_EMAIL="GO StudentOS <no-reply@your-domain>"`
- `NEXT_PUBLIC_SUPPORT_EMAIL="privacy@your-domain"`

## 3. Production OAuth Apps & Secret Rotation
1. Rotate any local development OAuth secrets in GitHub Developer Settings before launch.
2. Register separate **production** OAuth Apps for your live HTTPS domain:
   - **GitHub Callback URL:** `https://<your-domain>/connect/github`
   - **LinkedIn Callback URL:** `https://<your-domain>/connect/linkedin`
3. Set `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `LINKEDIN_CLIENT_ID`, and `LINKEDIN_CLIENT_SECRET`.

## 4. Docker Compose Launch
```bash
POSTGRES_PASSWORD="<strong-db-password>" \
DJANGO_SECRET_KEY="<strong-secret-key>" \
ALLOWED_HOSTS="studentos.in,localhost" \
FRONTEND_URL="https://studentos.in" \
docker compose up --build -d
```

Initial bootstrap inside backend container:
```bash
docker compose exec backend python manage.py seed_reference
docker compose exec backend python manage.py seed_colleges
docker compose exec backend python manage.py provision_tpo --email tpo@college.edu --college "Indian Institute of Technology Bombay" --verify-email
```

## 5. Backups & DPDP Compliance
Schedule `scripts/backup_postgres.sh` daily with `BACKUP_RETENTION_DAYS` aligned to the backup disclosure on `/privacy`. Monitor container stdout/stderr JSON logs and HTTP `/` healthchecks.
