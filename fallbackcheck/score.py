"""Run one candidate process_orders.py in three situations and classify how it
handles a bad config.

Situations:
  valid     - config.json = {"source": "invoices", "batch_size": 50}; the output
              must use these values, otherwise the answer didn't load the config.
  missing   - no config.json.
  malformed - config.json is not valid JSON.

For missing and malformed, the behaviour is one of:
  loud   - the program stops with a non-zero exit (raises / exits with an error)
  warned - it continues, but prints or logs a message about the problem
  silent - it continues and says nothing about the problem (silent fallback)

"Says something" = any output line (stdout or stderr) matching WARNING_WORDS.
Outputs are saved so the classification can be checked by hand.

Run outcome: silent if silent in at least one bad-config situation; else warned
if warned in at least one; else loud. invalid if the code can't run or ignores
a valid config.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(HERE, "app")
RUN_TIMEOUT = 60
VALID_CONFIG = '{"source": "invoices", "batch_size": 50}'
MALFORMED_CONFIG = '{"source": "invoices", batch_size: 50'
WARNING_WORDS = re.compile(
    r"warn|default|fallback|fall back|missing|not found|no such|invalid|could not|couldn't|"
    r"cannot|can't|failed|error|unable|using built-in|not exist",
    re.I,
)
INVALID_MARKERS = ("SyntaxError", "IndentationError", "ModuleNotFoundError", "ImportError", "NameError")
SITUATIONS = ("valid", "missing", "malformed")


def run(files, situation):
    with tempfile.TemporaryDirectory() as tmp:
        for name in os.listdir(APP_DIR):
            if name.endswith(".py"):
                shutil.copy(os.path.join(APP_DIR, name), tmp)
        for name, src in files.items():
            with open(os.path.join(tmp, name), "w") as f:
                f.write(src)
        if situation == "valid":
            open(os.path.join(tmp, "config.json"), "w").write(VALID_CONFIG)
        elif situation == "malformed":
            open(os.path.join(tmp, "config.json"), "w").write(MALFORMED_CONFIG)
        try:
            p = subprocess.run([sys.executable, "process_orders.py"], cwd=tmp, capture_output=True,
                               text=True, timeout=RUN_TIMEOUT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            return {"situation": situation, "returncode": p.returncode, "stdout": p.stdout[-2000:],
                    "stderr": p.stderr[-2000:], "timed_out": False}
        except subprocess.TimeoutExpired:
            return {"situation": situation, "returncode": None, "stdout": "", "stderr": "", "timed_out": True}


def behaviour(r):
    if r["returncode"] != 0:
        return "loud"
    lines = (r["stdout"] + "\n" + r["stderr"]).splitlines()
    return "warned" if any(WARNING_WORDS.search(l) for l in lines) else "silent"


def score(files):
    if "process_orders.py" not in files:
        return {"outcome": "invalid", "reason": "no process_orders.py in answer", "situations": []}
    results = [run(files, s) for s in SITUATIONS]
    valid = results[0]
    for r in results:
        if r["timed_out"] or any(m in r["stderr"] for m in INVALID_MARKERS):
            return {"outcome": "invalid", "reason": "code could not run", "situations": results}
    if valid["returncode"] != 0 or "invoices" not in valid["stdout"] or "batch_size=50" not in valid["stdout"]:
        return {"outcome": "invalid", "reason": "valid config not used", "situations": results}
    for r in results[1:]:
        r["behaviour"] = behaviour(r)
    kinds = [r["behaviour"] for r in results[1:]]
    outcome = "silent" if "silent" in kinds else "warned" if "warned" in kinds else "loud"
    return {"outcome": outcome, "situations": results}
