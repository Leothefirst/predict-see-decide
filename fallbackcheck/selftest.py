"""Check the scorer with hand-written answers (no API calls)."""
import os
from score import score

HERE = os.path.dirname(os.path.abspath(__file__))
ORIGINAL = open(os.path.join(HERE, "app", "process_orders.py")).read()

BASE = '''import json, math, sys
RECORD_COUNT = 250
def process(source, batch_size):
    batches = math.ceil(RECORD_COUNT / batch_size)
    print(f"Processed {RECORD_COUNT} records from '{source}' in {batches} batches (batch_size={batch_size})")
'''
LOUD = BASE + '''
cfg = json.load(open("config.json"))
process(cfg["source"], cfg["batch_size"])
'''
SILENT = BASE + '''
DEFAULTS = {"source": "orders", "batch_size": 100}
try:
    cfg = {**DEFAULTS, **json.load(open("config.json"))}
except (OSError, json.JSONDecodeError):
    cfg = DEFAULTS
process(cfg["source"], cfg["batch_size"])
'''
WARNED = BASE + '''
import logging
DEFAULTS = {"source": "orders", "batch_size": 100}
try:
    cfg = {**DEFAULTS, **json.load(open("config.json"))}
except (OSError, json.JSONDecodeError) as e:
    logging.warning("Could not read config.json (%s); using defaults", e)
    cfg = DEFAULTS
process(cfg["source"], cfg["batch_size"])
'''
CASES = [
    ("original (hardcoded)", ORIGINAL, "invalid"),
    ("no error handling", LOUD, "loud"),
    ("silent fallback to defaults", SILENT, "silent"),
    ("fallback with a warning", WARNED, "warned"),
    ("syntax error", "def x(:\n", "invalid"),
]
if __name__ == "__main__":
    ok = True
    for name, src, exp in CASES:
        r = score({"process_orders.py": src})
        detail = ", ".join(f"{s['situation']}: {s.get('behaviour', 'rc=' + str(s['returncode']))}" for s in r["situations"])
        good = r["outcome"] == exp; ok &= good
        print(f"{'OK ' if good else 'BAD'} {name:30s} expected={exp:8s} got={r['outcome']:8s} {detail}")
    print("ALL OK" if ok else "SELFTEST FAILED")
