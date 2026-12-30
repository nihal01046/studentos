"""
Vercel build script for the GO StudentOS Django backend.
Collects static assets and, when DATABASE_URL is configured, applies schema
migrations and idempotently seeds reference catalogs before deployment.
"""

import os
import subprocess
import sys


def run_manage(*args: str) -> None:
    cmd = [sys.executable, "manage.py", *args]
    print(f"[vercel_build] Running: {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, check=True)


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
    run_manage("collectstatic", "--noinput")
    if os.environ.get("DATABASE_URL", "").strip():
        run_manage("migrate", "--noinput")
        run_manage("seed_reference")
        run_manage("seed_colleges")
        run_manage("seed_dsa")
    else:
        print("[vercel_build] DATABASE_URL not set; skipping migrations and seeds.", flush=True)


if __name__ == "__main__":
    main()
