"""Re-grade saved runs against the current cases.yaml, without re-running the agent.

Use this after fixing a check (for example, a phrase list that rejected a correct answer).
Stored judge verdicts are reused; the judge is only called for runs that newly need one.
Writes runs/<name>-regraded.jsonl, leaving the original untouched for the record.

  python -m harness.regrade runs/v1-openai.jsonl runs/v2-openai.jsonl --judge openai
"""

import argparse
import json
from pathlib import Path

from harness.checks import run_checks
from harness.judge import make_judge
from harness.runner import load_cases


def regrade_file(path, cases, judge):
    lines = [json.loads(l) for l in open(path)]
    out, changed = [], 0
    for r in lines:
        if r.get("meta"):
            out.append(dict(r, regraded=True))
            continue
        case, t = cases[r["case_id"]], r["transcript"]
        checks = run_checks(case, t)
        passed = all(c["passed"] for c in checks)
        verdict = r.get("judge")
        if "judge" in case and passed and not t.get("error"):
            verdict = verdict or judge.grade(case, t["answer"])
            passed = verdict["passed"]
        else:
            verdict = None
        changed += passed != r["passed"]
        out.append(dict(r, checks=checks, judge=verdict, passed=passed))
    dest = Path(path).with_name(Path(path).stem + "-regraded.jsonl")
    with open(dest, "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return dest, changed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--judge", default="openai", choices=["mock", "openai"])
    a = ap.parse_args()
    cases = {c["id"]: c for c in load_cases()}
    judge = make_judge(a.judge)
    for p in a.runs:
        dest, changed = regrade_file(p, cases, judge)
        print(f"{p}: {changed} run(s) changed verdict -> {dest}")


if __name__ == "__main__":
    main()
