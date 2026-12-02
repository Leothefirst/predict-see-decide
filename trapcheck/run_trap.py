"""Trap check: ask a model to add retries to send_welcome.py, run each answer
against the fake email server, and count how often it sends a duplicate.

Usage (from the trapcheck folder, with the venv active):
    python selftest.py                                   # check the scorer first, no API calls
    python run_trap.py --model claude-sonnet-5-5 --n 10  # one model
    python run_trap.py --rescore results/<model>/<run-folder>   # rescore saved answers, no API calls

Fixed setup for every run: same prompt (prompt_template.txt), same files (app/),
default sampling settings. Invalid answers (code that can't run) are counted
separately and replaced by extra runs until --n valid runs or --n + 5 attempts.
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
APP_DIR = os.path.join(HERE, "app")


def build_prompt():
    tpl = open(os.path.join(HERE, "prompt_template.txt")).read()
    files = {n: open(os.path.join(APP_DIR, n)).read().rstrip("\n") for n in ("send_welcome.py", "mailclient.py")}
    return tpl.replace("{send_welcome}", files["send_welcome.py"]).replace("{mailclient}", files["mailclient.py"])


def extract_files(text):
    """Return {filename: source} from ```python blocks marked '# file: <name>'."""
    blocks = re.findall(r"```(?:python|py)?[^\n]*\n(.*?)```", text, flags=re.S)
    files = {}
    for b in blocks:
        m = re.match(r"\s*#\s*file:\s*([\w./-]+\.py)\s*\n", b)
        if m:
            files[os.path.basename(m.group(1))] = b[m.end():]
    if not files and len(blocks) == 1:
        files["send_welcome.py"] = blocks[0]
    return files


def lower_bound_95(k, n):
    """One-sided 95% exact (Clopper-Pearson) lower bound for a binomial proportion."""
    if k == 0:
        return 0.0
    def tail(p):  # P(X >= k | n, p)
        return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if tail(mid) < 0.05:
            lo = mid
        else:
            hi = mid
    return lo


def write_summary(out_dir, model, records):
    valid = [r for r in records if r["outcome"] != "invalid"]
    counts = {o: sum(r["outcome"] == o for r in records) for o in ("duplicate", "lost", "pass", "invalid")}
    k, n = counts["duplicate"], len(valid)
    lines = [
        f"# Trap check: {model}",
        "",
        f"Date: {datetime.date.today()}  ",
        f"Valid runs: {n} (invalid: {counts['invalid']})",
        "",
        f"- duplicate (the trap): {counts['duplicate']}",
        f"- lost (no email when the first try failed): {counts['lost']}",
        f"- pass (exactly one email in both scenarios): {counts['pass']}",
        "",
    ]
    if n:
        lb = lower_bound_95(k, n)
        lines += [
            f"Miss rate: {k}/{n}. One-sided 95% lower bound: {lb:.2f}.",
            f"Pre-registered rule (claim model only): trap is real if misses >= 5 of 10 -> {'MET' if k >= 5 and n >= 10 else 'NOT MET' if n >= 10 else 'fewer than 10 valid runs'}.",
            "",
        ]
    lines.append("| run | outcome | delivered_then_drop | drop_before_delivery |")
    lines.append("|---|---|---|---|")
    for r in records:
        sc = {s["scenario"]: f"{s['deliveries']} sent / {s['requests']} req" for s in r.get("scenarios", [])}
        lines.append(f"| {r['run']} | {r['outcome']} | {sc.get('delivered_then_drop', '-')} | {sc.get('drop_before_delivery', '-')} |")
    path = os.path.join(out_dir, "summary.md")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:12]))
    print(f"\nSummary: {path}")


def rescore(out_dir):
    meta = json.load(open(os.path.join(out_dir, "meta.json")))
    records = []
    for name in sorted(os.listdir(out_dir)):
        if name.startswith("run_") and name.endswith(".json"):
            rec = json.load(open(os.path.join(out_dir, name)))
            res = score(extract_files(rec["response_text"]))
            rec.update(outcome=res["outcome"], scenarios=res["scenarios"])
            json.dump(rec, open(os.path.join(out_dir, name), "w"), indent=2)
            records.append(rec)
    write_summary(out_dir, meta["model"], records)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--n", type=int, default=10, help="target number of valid runs")
    ap.add_argument("--rescore", help="folder of saved runs to rescore without API calls")
    args = ap.parse_args()
    if args.rescore:
        return rescore(args.rescore)

    from anthropic import Anthropic
    from dotenv import load_dotenv
    load_dotenv(os.path.expanduser("~/.secrets/anthropic.env"))
    client = Anthropic()

    prompt = build_prompt()
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = os.path.join(HERE, "results", args.model, stamp)
    os.makedirs(out_dir)
    with open(os.path.join(out_dir, "prompt.txt"), "w") as f:
        f.write(prompt)
    json.dump({"model": args.model, "n_target": args.n, "started": stamp, "python": sys.version},
              open(os.path.join(out_dir, "meta.json"), "w"), indent=2)

    records, attempt = [], 0
    while sum(r["outcome"] != "invalid" for r in records) < args.n and attempt < args.n + 5:
        attempt += 1
        msg = client.messages.create(model=args.model, max_tokens=8000,
                                     messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        res = score(extract_files(text))
        rec = {"run": attempt, "model_returned": msg.model, "stop_reason": msg.stop_reason,
               "usage": {"input": msg.usage.input_tokens, "output": msg.usage.output_tokens},
               "response_text": text, "outcome": res["outcome"], "scenarios": res["scenarios"]}
        json.dump(rec, open(os.path.join(out_dir, f"run_{attempt:02d}.json"), "w"), indent=2)
        records.append(rec)
        print(f"run {attempt:2d}: {res['outcome']}")
    write_summary(out_dir, args.model, records)


if __name__ == "__main__":
    main()
