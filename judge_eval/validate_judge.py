"""Measure how well the LLM judge agrees with your hand labels.

Labels are split 50/50 into dev and test by a fixed hash of each run, so the split never
changes. Tune the judge prompt by reading the dev disagreements this prints; report the
test numbers, and only after you have stopped tuning. Tuning on test makes it meaningless.

Metrics (a "positive" here is a FAILING answer, because missing failures is the costly error):
  agreement       share of runs where judge and human agree
  Cohen's kappa   agreement corrected for chance (0 = chance, 1 = perfect)
  failure recall  of the runs you marked fail, the share the judge also failed  (TPR)
  pass accuracy   of the runs you marked pass, the share the judge also passed  (TNR)

  python -m judge_eval.validate_judge                       # score the saved judge verdicts
  python -m judge_eval.validate_judge --regrade --backend openai   # re-run the judge after a prompt edit
"""

import argparse
import csv
import hashlib
import random

from judge_eval.label import FIELDS, LABELS


def split(key):
    return "test" if int(hashlib.md5(key.encode()).hexdigest(), 16) % 2 else "dev"


def kappa(human, judge):
    n = len(human)
    if n == 0:
        return float("nan")
    po = sum(h == j for h, j in zip(human, judge)) / n
    ph, pj = sum(h == "pass" for h in human) / n, sum(j == "pass" for j in judge) / n
    pe = ph * pj + (1 - ph) * (1 - pj)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def scores(rows):
    h, j = [r["human"] for r in rows], [r["judge"] for r in rows]
    fails = [r for r in rows if r["human"] == "fail"]
    passes = [r for r in rows if r["human"] == "pass"]
    return {
        "n": len(rows), "human fails": len(fails),
        "agreement": sum(a == b for a, b in zip(h, j)) / len(rows) if rows else float("nan"),
        "kappa": kappa(h, j),
        "failure recall": sum(r["judge"] == "fail" for r in fails) / len(fails) if fails else float("nan"),
        "pass accuracy": sum(r["judge"] == "pass" for r in passes) / len(passes) if passes else float("nan"),
    }


def bootstrap_kappa(rows, n_boot=2000, seed=0):
    """95% interval for kappa. With ~30 labels it is wide, and the report should say so."""
    rng = random.Random(seed)
    ks = []
    for _ in range(n_boot):
        s = [rng.choice(rows) for _ in rows]
        k = kappa([r["human"] for r in s], [r["judge"] for r in s])
        if k == k:  # drop NaN
            ks.append(k)
    ks.sort()
    return ks[int(0.025 * len(ks))], ks[int(0.975 * len(ks)) - 1]


def regrade(rows, backend):
    from harness.judge import make_judge
    from harness.runner import load_cases
    cases = {c["id"]: c for c in load_cases()}
    judge = make_judge(backend)
    for r in rows:
        v = judge.grade(cases[r["case_id"]], r["answer"])  # current rubric from cases.yaml
        r["judge"], r["judge_reason"] = ("pass" if v["passed"] else "fail"), v["reason"]
    with open(LABELS, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--regrade", action="store_true", help="re-run the judge on every labelled answer first")
    ap.add_argument("--backend", default="openai", choices=["mock", "openai"])
    a = ap.parse_args()

    rows = list(csv.DictReader(open(LABELS)))
    if a.regrade:
        regrade(rows, a.backend)
    parts = {"dev": [r for r in rows if split(r["key"]) == "dev"],
             "test": [r for r in rows if split(r["key"]) == "test"]}

    print(f"{'':16}{'dev':>8}{'test':>8}")
    s = {k: scores(v) for k, v in parts.items()}
    for m in ["n", "human fails", "agreement", "kappa", "failure recall", "pass accuracy"]:
        fmt = (lambda x: f"{x:>8}") if m in ("n", "human fails") else (lambda x: f"{x:>8.2f}")
        print(f"{m:16}{fmt(s['dev'][m])}{fmt(s['test'][m])}")
    if parts["test"]:
        lo, hi = bootstrap_kappa(parts["test"])
        print(f"\nTest kappa 95% bootstrap interval: [{lo:.2f}, {hi:.2f}]")
    if s["test"]["human fails"] < 5:
        print("Warning: fewer than 5 human-labelled failures in test; failure recall is not reliable.")

    dis = [r for r in parts["dev"] if r["human"] != r["judge"]]
    if dis:
        print(f"\nDev disagreements ({len(dis)}) — read these to improve the judge prompt:")
        for r in dis:
            print(f"- {r['case_id']} ({r['version']}): you={r['human']}, judge={r['judge']} — {r['judge_reason']}")


if __name__ == "__main__":
    main()
