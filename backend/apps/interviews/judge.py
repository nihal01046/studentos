"""
Isolated DSA Code Execution Judge for StudentOS.
Never executes arbitrary student code inside the main Django process.
If no isolated sandbox runtime (Docker) is configured/available, fails honestly with JudgeUnavailableError.
"""

import json
import os
import shutil
import subprocess
import time
from typing import Any, Callable, Dict, List


class JudgeUnavailableError(Exception):
    pass


class SubmissionValidationError(Exception):
    pass


SUPPORTED_LANGUAGES = {"python"}


def is_docker_sandbox_available() -> bool:
    """
    Returns True only when DSA_SANDBOX_MODE=docker and the docker CLI responds cleanly.
    """
    mode = os.environ.get("DSA_SANDBOX_MODE", "unavailable").strip().lower()
    if mode != "docker":
        return False
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return False
    try:
        probe = subprocess.run(
            [docker_bin, "version", "--format", "{{.Server.Version}}"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        return probe.returncode == 0
    except Exception:
        return False


def build_python_harness(code: str, test_cases: List[Dict[str, Any]]) -> str:
    """
    Builds a self-contained stdin Python script that compiles student code, executes
    configured test cases, measures elapsed wall time, and prints JSON results.
    """
    payload_json = json.dumps({"code": code, "test_cases": test_cases or []})
    harness = f"""
import json
import sys
import time
import io
import contextlib

_PAYLOAD = json.loads({json.dumps(payload_json)})
_USER_CODE = _PAYLOAD["code"]
_CASES = _PAYLOAD["test_cases"]

_stdout_buf = io.StringIO()
_ns = {{}}

try:
    compiled = compile(_USER_CODE, "solution.py", "exec")
except SyntaxError as exc:
    print(json.dumps({{
        "status": "syntax_error",
        "passed": False,
        "runtime_ms": 0,
        "stdout": "",
        "stderr": f"SyntaxError on line {{exc.lineno}}: {{exc.msg}}",
        "test_results": [],
    }}))
    sys.exit(0)

_start = time.perf_counter()
try:
    with contextlib.redirect_stdout(_stdout_buf):
        exec(compiled, _ns)
except Exception as exc:
    _elapsed = max(1, int(round((time.perf_counter() - _start) * 1000)))
    print(json.dumps({{
        "status": "runtime_error",
        "passed": False,
        "runtime_ms": _elapsed,
        "stdout": _stdout_buf.getvalue(),
        "stderr": f"{{type(exc).__name__}}: {{exc}}",
        "test_results": [],
    }}))
    sys.exit(0)

_results = []
_all_passed = True

if not _CASES:
    print(json.dumps({{
        "status": "unavailable",
        "passed": None,
        "runtime_ms": None,
        "stdout": _stdout_buf.getvalue(),
        "stderr": "No executable test cases configured for this problem.",
        "test_results": [],
    }}))
    sys.exit(0)

for idx, tc in enumerate(_CASES, start=1):
    entry = tc.get("entrypoint")
    args = tc.get("args", [])
    expected = tc.get("expected")
    fn = _ns.get(entry) if entry else None
    if not callable(fn):
        _all_passed = False
        _results.append({{"case": idx, "passed": False, "error": f"Function '{{entry}}' is not defined."}})
        continue
    try:
        with contextlib.redirect_stdout(_stdout_buf):
            actual = fn(*args)
        case_ok = actual == expected
        if not case_ok:
            _all_passed = False
        _results.append({{
            "case": idx,
            "passed": case_ok,
            "expected": expected,
            "actual": actual,
        }})
    except Exception as exc:
        _all_passed = False
        _elapsed = max(1, int(round((time.perf_counter() - _start) * 1000)))
        print(json.dumps({{
            "status": "runtime_error",
            "passed": False,
            "runtime_ms": _elapsed,
            "stdout": _stdout_buf.getvalue(),
            "stderr": f"Case {{idx}} {{type(exc).__name__}}: {{exc}}",
            "test_results": _results,
        }}))
        sys.exit(0)

_elapsed = max(1, int(round((time.perf_counter() - _start) * 1000)))
print(json.dumps({{
    "status": "passed" if _all_passed else "failed",
    "passed": _all_passed,
    "runtime_ms": _elapsed,
    "stdout": _stdout_buf.getvalue(),
    "stderr": "",
    "test_results": _results,
}}))
"""
    return harness.strip()


def _run_in_docker(harness_script: str, timeout_seconds: int = 3) -> subprocess.CompletedProcess:
    docker_bin = shutil.which("docker")
    cmd = [
        docker_bin,
        "run",
        "--rm",
        "--network=none",
        "--read-only",
        "--memory=128m",
        "--cpus=0.5",
        "--pids-limit=32",
        "-i",
        "python:3.12-alpine",
        "python",
        "-I",
        "-",
    ]
    return subprocess.run(
        cmd,
        input=harness_script,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
    )


def evaluate_dsa_submission(
    problem,
    code: str,
    language: str = "python",
    runner: Callable[[str, int], subprocess.CompletedProcess] | None = None,
    timeout_seconds: int = 3,
) -> Dict[str, Any]:
    """
    Validates submission input and runs code in an isolated container sandbox.
    Raises SubmissionValidationError on empty/unsupported input.
    Raises JudgeUnavailableError when no isolated sandbox runtime is available.
    """
    if not code or not code.strip():
        raise SubmissionValidationError("Submission code cannot be empty.")

    lang = (language or "python").strip().lower()
    if lang not in SUPPORTED_LANGUAGES:
        raise SubmissionValidationError(
            f"Unsupported language '{lang}'. Supported languages: {', '.join(sorted(SUPPORTED_LANGUAGES))}."
        )

    test_cases = list(getattr(problem, "test_cases", None) or [])
    if runner is None and not is_docker_sandbox_available():
        raise JudgeUnavailableError(
            "Judge unavailable: isolated container execution sandbox is not configured on this server."
        )

    if not test_cases:
        raise JudgeUnavailableError(
            "Judge unavailable: no executable test suite is configured for this problem."
        )

    harness = build_python_harness(code, test_cases)
    exec_fn = runner or _run_in_docker

    t0 = time.perf_counter()
    try:
        proc = exec_fn(harness, timeout_seconds)
    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "passed": False,
            "runtime_ms": timeout_seconds * 1000,
            "stdout": "",
            "stderr": f"Time Limit Exceeded ({timeout_seconds}s).",
            "test_results": [],
        }

    measured_ms = max(1, int(round((time.perf_counter() - t0) * 1000)))
    raw_out = (proc.stdout or "").strip()
    raw_err = (proc.stderr or "").strip()

    if raw_out:
        try:
            parsed = json.loads(raw_out.splitlines()[-1])
            return {
                "status": parsed.get("status", "failed"),
                "passed": parsed.get("passed", False),
                "runtime_ms": parsed.get("runtime_ms") if parsed.get("runtime_ms") is not None else measured_ms,
                "stdout": parsed.get("stdout", ""),
                "stderr": parsed.get("stderr", raw_err),
                "test_results": parsed.get("test_results", []),
            }
        except json.JSONDecodeError:
            pass

    return {
        "status": "runtime_error",
        "passed": False,
        "runtime_ms": measured_ms,
        "stdout": raw_out,
        "stderr": raw_err or f"Sandbox exited with code {proc.returncode}.",
        "test_results": [],
    }
