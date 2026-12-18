"""Hand-label judged runs, blind to the judge's verdict.

Shows each judged answer with its question and rubric and asks you: pass or fail?
Your labels are the ground truth the judge is validated against. Labels are saved after
every answer, so you can stop with q and resume later.

  python -m judge_eval.label runs/v1-openai.jsonl runs/v2-openai.jsonl --n 60
"""

import argparse
import csv
import json
import random
import textwrap
from pathlib import Path

LABELS = Path(__file__).resolve().parent / "labels.csv"
FIELDS = ["key", "case_id", "flow", "version", "question", "rubric", "answer", "human", "judge", "judge_reason"]


def judged_runs(paths):
    import yaml
    cases = {c["id"]: c for c in yaml.safe_load(open(Path(__file__).resolve().parent.parent / "cases" / "cases.yaml"))}
    for p in paths:
        for line in open(p):
            r = json.loads(line)
            if r.get("meta") or not r.get("judge"):
                continue
            yield {"key": f"{Path(p).stem}|{r['case_id']}|{r['run']}", "case_id": r["case_id"],
                   "flow": r["flow"], "version": r["version"], "question": r["transcript"]["question"],
                   "rubric": cases[r["case_id"]]["judge"]["rubric"], "answer": r["transcript"]["answer"],
                   "judge": "pass" if r["judge"]["passed"] else "fail", "judge_reason": r["judge"]["reason"]}


def load_labels():
    if not LABELS.exists():
        return []
    return list(csv.DictReader(open(LABELS)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--n", type=int, default=60, help="total labels to collect")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    done = load_labels()
    seen = {r["key"] for r in done}
    pool = [r for r in judged_runs(a.runs) if r["key"] not in seen]
    random.Random(a.seed).shuffle(pool)  # mixes versions and cases so you don't anchor on order
    need = max(0, a.n - len(done))
    print(f"{len(done)} labelled so far, {need} to go ({len(pool)} judged runs available).")
    print("Answer p (pass), f (fail), s (skip), q (quit). The judge's verdict is hidden.\n")

    new_file = not LABELS.exists()
    with open(LABELS, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for r in pool[:need * 2]:  # extra headroom for skips
            if need == 0:
                break
            print("=" * 80)
            print(f"[{r['case_id']} · {r['version']}]  Q: {r['question']}")
            print(textwrap.fill(f"Rubric: {r['rubric']}", 100))
            print("-" * 80)
            print(r["answer"])
            print("-" * 80)
            while (ans := input("pass/fail? [p/f/s/q] ").strip().lower()) not in {"p", "f", "s", "q"}:
                pass
            if ans == "q":
                break
            if ans == "s":
                continue
            w.writerow(dict(r, human="pass" if ans == "p" else "fail"))
            f.flush()
            need -= 1
    print(f"\nSaved to {LABELS}. Next: python -m judge_eval.validate_judge")


if __name__ == "__main__":
    main()
