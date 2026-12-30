"""
Runner for Phase 2 Smoke Verification
Launches Django dev server, executes smoke tests, and terminates cleanly.
"""

import os
import subprocess
import sys
import time
import urllib.request
import urllib.error

os.environ["ANSICON"] = "1"
os.environ["DJANGO_COLORS"] = "nocolor"

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, PROJECT_ROOT)

from tests.api.smoke_phase2 import run_smoke as run_smoke_phase2
from tests.api.smoke_phase3 import run_smoke as run_smoke_phase3
from tests.api.smoke_phase4 import run_smoke as run_smoke_phase4
from tests.api.smoke_phase5_6 import run_smoke as run_smoke_phase5_6
from tests.api.smoke_phase7 import run_smoke as run_smoke_phase7
from tests.api.smoke_phase8 import run_smoke as run_smoke_phase8
from tests.api.smoke_phase9 import run_smoke as run_smoke_phase9
from tests.api.smoke_phase10 import run_smoke as run_smoke_phase10
from tests.api.smoke_mvp_gate import run_mvp_gate


def main():
    print("Launching test Django server...", flush=True)
    err_file = os.path.join(PROJECT_ROOT, "backend_err.log")
    mail_file = os.path.join(PROJECT_ROOT, "backend_mail.log")
    os.environ["STUDENTOS_SMOKE_MAIL_LOG"] = mail_file

    with open(err_file, "w", encoding="utf-8") as ef, open(mail_file, "w", encoding="utf-8") as mf:
        env = dict(
            os.environ,
            DJANGO_COLORS="nocolor",
            PYTHONUNBUFFERED="1",
            EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend",
        )
        server_process = subprocess.Popen(
            [sys.executable, "-u", os.path.join(PROJECT_ROOT, "backend", "manage.py"), "runserver", "127.0.0.1:8000", "--noreload"],
            stdout=mf,
            stderr=ef,
            env=env,
            cwd=os.path.join(PROJECT_ROOT, "backend"),
        )

    try:
        # Wait for server to bind port 8000
        ready = False
        for i in range(30):
            time.sleep(0.5)
            if server_process.poll() is not None:
                print("Server failed to start (exited with code)", server_process.returncode, flush=True)
                if os.path.exists(err_file):
                    with open(err_file, "r") as ef:
                        print("Server stderr:\n", ef.read(), flush=True)
                sys.exit(1)
            try:
                with urllib.request.urlopen("http://127.0.0.1:8000/api/v1/auth/csrf/", timeout=1) as res:
                    if res.status == 200:
                        ready = True
                        break
            except Exception:
                pass

        if not ready:
            print("Server did not become ready in time.", flush=True)
            sys.exit(1)

        print("Server is listening on 127.0.0.1:8000. Executing Phase 2 smoke tests...", flush=True)
        run_smoke_phase2()

        print("\nExecuting Phase 3 smoke tests...", flush=True)
        run_smoke_phase3()

        print("\nExecuting Phase 4 smoke tests...", flush=True)
        run_smoke_phase4()

        print("\nExecuting Phase 4.5 MVP Gate suite...", flush=True)
        run_mvp_gate()

        print("\nExecuting Phase 5 & 6 smoke tests...", flush=True)
        run_smoke_phase5_6()

        print("\nExecuting Phase 7 smoke tests...", flush=True)
        run_smoke_phase7()

        print("\nExecuting Phase 8 smoke tests...", flush=True)
        run_smoke_phase8()

        print("\nExecuting Phase 9 smoke tests...", flush=True)
        run_smoke_phase9()

        print("\nExecuting Phase 10 smoke tests...", flush=True)
        run_smoke_phase10()

    finally:
        print("Terminating test server...")
        server_process.terminate()
        try:
            server_process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server_process.kill()
            server_process.wait(timeout=3)
        if os.path.exists(mail_file):
            try:
                os.remove(mail_file)
            except OSError:
                pass
        print("Test server terminated.")


if __name__ == "__main__":
    main()
