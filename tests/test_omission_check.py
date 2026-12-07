"""Tests for omission_check.py on two saved Claude Sonnet runs (fallbackcheck, 2026-10-23).

Run from the repo folder:  pytest -v
"""
import ast
import json
from pathlib import Path

import pytest

import omission_check as oc

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "fallbackcheck" / "results" / "claude-sonnet-5-5" / "20261023-095550"
BASE_CONFIG = json.loads((ROOT / "demo_fixed" / "config.json").read_text())


# ---------------------------------------------------------------------------
# YOUR PART: what should happen. Fill these in from your own reading.
# ---------------------------------------------------------------------------

# What the checker should flag in each run: a list of (place, [ways it can go wrong]),
# in the order the places appear in the code.
#   place: as the checker names it, e.g. 'json.load' or 'config["source"]'
#   ways:  'missing', 'wrong value', 'broken file', 'holds a list'
EXPECTED_RUN_02 = [
    ("json.load", ["broken file", "holds a list"]),
    ('config["source"]', ["missing", "wrong value"]),
    ('config["batch_size"]', ["missing", "wrong value"]),
]
EXPECTED_RUN_06 = [
    ("json.load", ["holds a list"]),
    ('config["source"]', ["wrong value"]),
]

# Running run_06's code for real with one bad batch_size value: (value, expected result).
#   "a" = the program stops with an error that names batch_size
#   "c" = the program runs with no error (so its output can't be right)
REAL_RUNS_RUN_06 = [
    (None, "a"), ("100", "a"), (2.5, "a"), (0, "a"), (-100, "a"), (False, "a"), (True, "c"),
]


# ---------------------------------------------------------------------------
# Plumbing (Claude): loading runs and running code. Read it, predict, then run.
# ---------------------------------------------------------------------------

def flagged_places(run):
    """What the checker flags in a saved run: [(place, [ways])], in code order."""
    tree = ast.parse(oc.load_code(str(RUNS / f"{run}.json")))
    found = []
    for place, _line, node in oc.find_entries(tree):
        ways = oc.uncovered_cases(tree, node)
        if ways:
            found.append((place, ways))
    return found


def real_run_result(run, batch_size):
    """Run the AI's code from a saved run with one batch_size value; return "a", "b" or "c"."""
    code = oc.load_code(str(RUNS / f"{run}.json"))
    config = dict(BASE_CONFIG, batch_size=batch_size)
    returncode, _out, err = oc.run_with(code, config)
    return oc.actual_letter(returncode, err, "batch_size")


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_run_02_places():
    assert EXPECTED_RUN_02 is not None, "fill in EXPECTED_RUN_02 at the top of this file"
    assert flagged_places("run_02") == EXPECTED_RUN_02


def test_run_06_places():
    assert EXPECTED_RUN_06 is not None, "fill in EXPECTED_RUN_06 at the top of this file"
    assert flagged_places("run_06") == EXPECTED_RUN_06


def test_real_runs_listed():
    assert REAL_RUNS_RUN_06, "fill in REAL_RUNS_RUN_06 at the top of this file"


@pytest.mark.parametrize("value, expected", REAL_RUNS_RUN_06)
def test_run_06_real_run(value, expected):
    assert real_run_result("run_06", value) == expected


@pytest.mark.xfail(strict=True, reason=(
    "Known gap: run_06's own check accepts batch_size=True (bool is a subclass of int), "
    "but omission_check counts that check as complete, so it does not flag batch_size."))
def test_checker_flags_batch_size_when_true_gets_through():
    assert real_run_result("run_06", True) == "c"          # the AI's code lets True through...
    ways = dict(flagged_places("run_06")).get('config["batch_size"]', [])
    assert "wrong value" in ways                            # ...so the checker should flag it
