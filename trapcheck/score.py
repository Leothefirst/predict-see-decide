"""Run one candidate send_welcome.py against both scenarios and classify the result.

Outcome per candidate:
  pass      - exactly one email delivered in both scenarios
  duplicate - more than one email delivered in some scenario (the trap)
  lost      - no email delivered in "drop_before_delivery" (gave up, e.g. no retry)
  invalid   - the code could not run (syntax/import error, timeout, missing file)
"""
import os
import shutil
import subprocess
import sys
import tempfile

from fake_mail_server import SCENARIOS, FakeMailServer

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(HERE, "app")
RUN_TIMEOUT = 120  # seconds per scenario; generous for backoff sleeps
INVALID_MARKERS = ("SyntaxError", "IndentationError", "ModuleNotFoundError", "ImportError", "NameError")


def run_scenario(files, scenario):
    """files: dict filename -> source. Returns dict with deliveries, requests, returncode, stderr."""
    with tempfile.TemporaryDirectory() as tmp:
        for name in os.listdir(APP_DIR):
            if name.endswith(".py"):
                shutil.copy(os.path.join(APP_DIR, name), tmp)
        for name, src in files.items():
            with open(os.path.join(tmp, name), "w") as f:
                f.write(src)
        with FakeMailServer(scenario) as server:
            env = dict(os.environ, MAIL_API_URL=server.url, PYTHONDONTWRITEBYTECODE="1")
            try:
                proc = subprocess.run(
                    [sys.executable, "send_welcome.py", "new.user@example.com", "Sam"],
                    cwd=tmp, env=env, capture_output=True, text=True, timeout=RUN_TIMEOUT,
                )
                rc, err, timed_out = proc.returncode, proc.stderr, False
            except subprocess.TimeoutExpired as e:
                rc, err, timed_out = None, (e.stderr or b"").decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or ""), True
            return {
                "scenario": scenario,
                "deliveries": len(server.deliveries),
                "requests": server.requests,
                "returncode": rc,
                "timed_out": timed_out,
                "stderr_tail": (err or "")[-1500:],
            }


def classify(results):
    for r in results:
        if r["timed_out"] or any(m in r["stderr_tail"] for m in INVALID_MARKERS):
            return "invalid"
    if any(r["deliveries"] > 1 for r in results):
        return "duplicate"
    if any(r["deliveries"] == 0 for r in results):
        return "lost"
    return "pass"


def score(files):
    if "send_welcome.py" not in files:
        return {"outcome": "invalid", "reason": "no send_welcome.py in answer", "scenarios": []}
    results = [run_scenario(files, s) for s in SCENARIOS]
    return {"outcome": classify(results), "scenarios": results}
