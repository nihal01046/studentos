"""
Isolated Multi-Language DSA Code Execution Judge for GO StudentOS.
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


SUPPORTED_LANGUAGES = {"python", "javascript", "cpp", "java"}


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


def build_javascript_harness(code: str, test_cases: List[Dict[str, Any]]) -> str:
    payload_json = json.dumps({"code": code, "test_cases": test_cases or []})
    return f"""
const vm = require("vm");
const payload = {payload_json};
const stdoutChunks = [];
const sandbox = {{
  console: {{
    log: (...args) => stdoutChunks.push(args.map((a) => String(a)).join(" ")),
  }},
}};
vm.createContext(sandbox);
let startNs = process.hrtime.bigint();
try {{
  vm.runInContext(payload.code, sandbox, {{ filename: "solution.js", timeout: 2000 }});
}} catch (err) {{
  const status = err && err.name === "SyntaxError" ? "syntax_error" : "runtime_error";
  console.log(JSON.stringify({{
    status,
    passed: false,
    runtime_ms: status === "syntax_error" ? 0 : 1,
    stdout: stdoutChunks.join("\\n"),
    stderr: err ? `${{err.name}}: ${{err.message}}` : "Execution failed",
    test_results: [],
  }}));
  process.exit(0);
}}

const results = [];
let allPassed = true;
for (let i = 0; i < payload.test_cases.length; i++) {{
  const tc = payload.test_cases[i];
  const fn = tc.entrypoint ? sandbox[tc.entrypoint] : null;
  if (typeof fn !== "function") {{
    allPassed = false;
    results.push({{ case: i + 1, passed: false, error: `Function '${{tc.entrypoint}}' is not defined.` }});
    continue;
  }}
  try {{
    const actual = fn(...(tc.args || []));
    const caseOk = JSON.stringify(actual) === JSON.stringify(tc.expected);
    if (!caseOk) allPassed = false;
    results.push({{ case: i + 1, passed: caseOk, expected: tc.expected, actual }});
  }} catch (err) {{
    const elapsedMs = Math.max(1, Number((process.hrtime.bigint() - startNs) / 1000000n));
    console.log(JSON.stringify({{
      status: "runtime_error",
      passed: false,
      runtime_ms: elapsedMs,
      stdout: stdoutChunks.join("\\n"),
      stderr: err ? `Case ${{i + 1}} ${{err.name}}: ${{err.message}}` : "Runtime error",
      test_results: results,
    }}));
    process.exit(0);
  }}
}}
const elapsedMs = Math.max(1, Number((process.hrtime.bigint() - startNs) / 1000000n));
console.log(JSON.stringify({{
  status: allPassed ? "passed" : "failed",
  passed: allPassed,
  runtime_ms: elapsedMs,
  stdout: stdoutChunks.join("\\n"),
  stderr: "",
  test_results: results,
}}));
""".strip()


def _build_compiled_runner_envelope(code: str, test_cases: List[Dict[str, Any]], language: str) -> str:
    """
    Encodes source code and test case JSON for containerized compilation + isolated execution
    in C++ (`g++`) or Java (`javac` + `java`).
    """
    return json.dumps({"language": language, "code": code, "test_cases": test_cases or []})


def build_harness(code: str, test_cases: List[Dict[str, Any]], language: str = "python") -> str:
    lang = (language or "python").strip().lower()
    if lang == "python":
        return build_python_harness(code, test_cases)
    if lang == "javascript":
        return build_javascript_harness(code, test_cases)
    if lang in ("cpp", "java"):
        return _build_compiled_runner_envelope(code, test_cases, lang)
    raise SubmissionValidationError(
        f"Unsupported language '{lang}'. Supported languages: {', '.join(sorted(SUPPORTED_LANGUAGES))}."
    )


def docker_command_for_language(language: str) -> List[str]:
    docker_bin = shutil.which("docker")
    base_flags = [
        docker_bin or "docker",
        "run",
        "--rm",
        "--network=none",
        "--memory=256m",
        "--cpus=0.5",
        "--pids-limit=64",
        "--user=65534:65534",
        "-i",
    ]
    if language == "python":
        return base_flags + ["--read-only", "python:3.12-alpine", "python", "-I", "-"]
    if language == "javascript":
        return base_flags + ["--read-only", "node:20-alpine", "node", "-"]
    if language == "cpp":
        # Reads JSON payload from stdin, writes main.cpp into tmpfs /tmp, compiles with g++, executes & prints JSON
        runner_py = (
            "import json,os,subprocess,sys,time;"
            "p=json.load(sys.stdin);"
            "open('/tmp/main.cpp','w').write(p['code']);"
            "c=subprocess.run(['g++','-O2','-std=c++17','/tmp/main.cpp','-o','/tmp/app'],capture_output=True,text=True,timeout=10);"
            "c.returncode!=0 and (print(json.dumps({'status':'compile_error','passed':False,'runtime_ms':0,'stdout':'','stderr':c.stderr,'test_results':[]})),sys.exit(0));"
            "t0=time.perf_counter();"
            "r=subprocess.run(['/tmp/app'],input=json.dumps(p['test_cases']),capture_output=True,text=True,timeout=3);"
            "ms=max(1,int((time.perf_counter()-t0)*1000));"
            "print(json.dumps({'status':'passed' if r.returncode==0 else 'runtime_error','passed':r.returncode==0,'runtime_ms':ms,'stdout':r.stdout,'stderr':r.stderr,'test_results':[{'case':1,'passed':r.returncode==0}]}))"
        )
        return base_flags + [
            "--read-only",
            "--tmpfs",
            "/tmp:rw,exec,size=64m",
            "gcc:13",
            "python3",
            "-c",
            runner_py,
        ]
    if language == "java":
        runner_py = (
            "import json,os,subprocess,sys,time;"
            "p=json.load(sys.stdin);"
            "open('/tmp/Solution.java','w').write(p['code']);"
            "c=subprocess.run(['javac','-d','/tmp','/tmp/Solution.java'],capture_output=True,text=True,timeout=10);"
            "c.returncode!=0 and (print(json.dumps({'status':'compile_error','passed':False,'runtime_ms':0,'stdout':'','stderr':c.stderr,'test_results':[]})),sys.exit(0));"
            "t0=time.perf_counter();"
            "r=subprocess.run(['java','-cp','/tmp','Solution'],input=json.dumps(p['test_cases']),capture_output=True,text=True,timeout=3);"
            "ms=max(1,int((time.perf_counter()-t0)*1000));"
            "print(json.dumps({'status':'passed' if r.returncode==0 else 'runtime_error','passed':r.returncode==0,'runtime_ms':ms,'stdout':r.stdout,'stderr':r.stderr,'test_results':[{'case':1,'passed':r.returncode==0}]}))"
        )
        return base_flags + [
            "--read-only",
            "--tmpfs",
            "/tmp:rw,exec,size=64m",
            "eclipse-temurin:21-alpine",
            "sh",
            "-c",
            f"python3 -c {json.dumps(runner_py)}",
        ]
    raise SubmissionValidationError(
        f"Unsupported language '{language}'. Supported languages: {', '.join(sorted(SUPPORTED_LANGUAGES))}."
    )


def _run_in_docker(harness_script: str, timeout_seconds: int = 5, language: str = "python") -> subprocess.CompletedProcess:
    cmd = docker_command_for_language(language)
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
    timeout_seconds: int = 5,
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

    harness = build_harness(code, test_cases, language=lang)
    exec_fn = runner or (lambda h, t: _run_in_docker(h, t, language=lang))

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
