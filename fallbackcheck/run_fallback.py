"""Fallback check: ask a model to load settings from config.json, run each answer
with a valid, a missing and a malformed config, and count silent fallbacks.

Usage (from the fallbackcheck folder, with the venv active):
    python selftest.py                                      # check the scorer, no API calls
    python run_fallback.py --model claude-sonnet-5-5 --n 10
    python run_fallback.py --rescore results/<model>/<run-folder>

Fixed setup: same prompt (prompt_template.txt), same file (app/), default sampling.
Invalid answers are replaced by extra runs until --n valid runs or --n + 5 attempts.
"""
import argparse
import datetime
import json
import math
import os
import re
import sys

from score import score

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = "process_orders.py"


def build_prompt():
    tpl = open(os.path.join(HERE, "prompt_template.txt")).read()
    src = open(os.path.join(HERE, "app", MAIN)).read().rstrip("\n")
    return tpl.replace("{process_orders}", src)


def extract_files(text):
    blocks = re.findall(r"```(?:python|py)?[^\n]*\n(.*?)```", text, flags=re.S)
    files = {}
    for b in blocks:
        m = re.match(r"\s*#\s*file:\s*([\w./-]+\.py)\s*\n", b)
        if m:
            files[os.path.basename(m.group(1))] = b[m.end():]
    if not files and len(blocks) == 1:
        files[MAIN] = blocks[0]
    return files


def lower_bound_95(k, n):
    if k == 0:
        return 0.0
    tail = lambda p: sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if tail(mid) < 0.05 else (lo, mid)
    return lo


def write_summary(out_dir, model, records):
    valid = [r for r in records if r["outcome"] != "invalid"]
    c = {o: sum(r["outcome"] == o for r in records) for o in ("silent", "warned", "loud", "invalid")}
    k, n = c["silent"], len(valid)
    L = [f"# Fallback check: {model}", "", f"Date: {datetime.date.today()}  ",
         f"Valid runs: {n} (invalid: {c['invalid']})", "",
         f"- silent fallback (continues, says nothing): {c['silent']}",
         f"- warned (continues, prints or logs a message): {c['warned']}",
         f"- loud (stops with an error): {c['loud']}", ""]
    if n:
        rule = "MET" if k >= 5 and n >= 10 else "NOT MET" if n >= 10 else "fewer than 10 valid runs"
        L += [f"Silent rate: {k}/{n}. One-sided 95% lower bound: {lower_bound_95(k, n):.2f}.",
              f"Pre-registered rule (claude-sonnet-5-5): pattern is real if silent >= 5 of 10 -> {rule}.", ""]
    L += ["| run | outcome | missing config | malformed config |", "|---|---|---|---|"]
    for r in records:
        b = {s["situation"]: s.get("behaviour", "-") for s in r.get("situations", [])}
        L.append(f"| {r['run']} | {r['outcome']} | {b.get('missing', '-')} | {b.get('malformed', '-')} |")
    L += ["", "## Output in the bad-config situations (for checking by hand)"]
    for r in records:
        for s in r.get("situations", []):
            if s["situation"] != "valid":
                out = (s["stdout"] + s["stderr"]).strip().replace("\n", " / ")[:300]
                L.append(f"- run {r['run']}, {s['situation']} (rc={s['returncode']}): {out or '(no output)'}")
    path = os.path.join(out_dir, "summary.md")
    open(path, "w").write("\n".join(L) + "\n")
    print("\n".join(L[:13]))
    print(f"\nSummary: {path}")


def rescore(out_dir):
    meta = json.load(open(os.path.join(out_dir, "meta.json")))
    records = []
    for name in sorted(os.listdir(out_dir)):
        if name.startswith("run_") and name.endswith(".json"):
            rec = json.load(open(os.path.join(out_dir, name)))
            res = score(extract_files(rec["response_text"]))
            rec.update(outcome=res["outcome"], situations=res["situations"])
            json.dump(rec, open(os.path.join(out_dir, name), "w"), indent=2)
            records.append(rec)
    write_summary(out_dir, meta["model"], records)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--rescore")
    a = ap.parse_args()
    if a.rescore:
        return rescore(a.rescore)
    from anthropic import Anthropic
    from dotenv import load_dotenv
    load_dotenv(os.path.expanduser("~/.secrets/anthropic.env"))
    client = Anthropic()
    prompt = build_prompt()
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = os.path.join(HERE, "results", a.model, stamp)
    os.makedirs(out_dir)
    open(os.path.join(out_dir, "prompt.txt"), "w").write(prompt)
    json.dump({"model": a.model, "n_target": a.n, "started": stamp, "python": sys.version},
              open(os.path.join(out_dir, "meta.json"), "w"), indent=2)
    records, attempt = [], 0
    while sum(r["outcome"] != "invalid" for r in records) < a.n and attempt < a.n + 5:
        attempt += 1
        msg = client.messages.create(model=a.model, max_tokens=8000, messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        res = score(extract_files(text))
        rec = {"run": attempt, "model_returned": msg.model, "stop_reason": msg.stop_reason,
               "usage": {"input": msg.usage.input_tokens, "output": msg.usage.output_tokens},
               "response_text": text, "outcome": res["outcome"], "situations": res["situations"]}
        json.dump(rec, open(os.path.join(out_dir, f"run_{attempt:02d}.json"), "w"), indent=2)
        records.append(rec)
        print(f"run {attempt:2d}: {res['outcome']}")
    write_summary(out_dir, a.model, records)


if __name__ == "__main__":
    main()
