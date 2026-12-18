"""Summarise a run, or compare a candidate version against a baseline.

Metrics
  pass@1  average chance a single run passes (mean pass rate over all runs)
  pass^k  share of cases that passed all k runs (how often the agent is reliably right)

Comparing versions, each case falls into one bucket:
  regression     passed k/k on baseline, failed >= MIN_FAILS of k on candidate
  watch          passed k/k on baseline, failed 1 of k on candidate (may be noise; rerun)
  fixed          failed >= MIN_FAILS on baseline, passed k/k on candidate
  flaky          baseline was itself unstable (1..k-1 passes), so a change proves nothing
  still failing  failed on both
  stable         passed k/k on both

  python -m harness.report runs/v1-mock.jsonl runs/v2-mock.jsonl
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN_FAILS = 2


def load(path):
    lines = [json.loads(l) for l in open(path)]
    meta = next(l for l in lines if l.get("meta"))
    return meta, [l for l in lines if not l.get("meta")]


def per_case(results):
    by = defaultdict(list)
    for r in results:
        by[r["case_id"]].append(r)
    return {cid: sorted(rs, key=lambda r: r["run"]) for cid, rs in by.items()}


def metrics(results, k):
    cases = per_case(results)
    rates = {cid: sum(r["passed"] for r in rs) / len(rs) for cid, rs in cases.items()}
    flows = defaultdict(list)
    for cid, rs in cases.items():
        flows[rs[0]["flow"]].append(cid)
    def agg(ids):
        return {"cases": len(ids),
                "pass@1": sum(rates[i] for i in ids) / len(ids),
                f"pass^{k}": sum(rates[i] == 1.0 for i in ids) / len(ids)}
    return agg(list(cases)), {f: agg(ids) for f, ids in sorted(flows.items())}


def why_failed(r):
    if r["transcript"].get("error"):
        return r["transcript"]["error"]
    bad = [c for c in r["checks"] if not c["passed"]]
    if bad:
        return "; ".join(f"{c['check']}: {c['reason']}" for c in bad)
    if r["judge"] and not r["judge"]["passed"]:
        return f"judge: {r['judge']['reason']}"
    return ""


def short(text, n=110):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1] + "…"


def compare(base, cand, k, min_fails=MIN_FAILS):
    b, c = per_case(base), per_case(cand)
    buckets = defaultdict(list)
    for cid in sorted(set(b) & set(c)):
        bp, cp = sum(r["passed"] for r in b[cid]), sum(r["passed"] for r in c[cid])
        cf = k - cp
        if bp == k and cp == k:
            buckets["stable"].append(cid)
        elif bp == k and cf >= min_fails:
            buckets["regression"].append(cid)
        elif bp == k and cf > 0:
            buckets["watch"].append(cid)
        elif 0 < bp < k:
            buckets["flaky"].append(cid)
        elif bp <= k - min_fails and cp == k:
            buckets["fixed"].append(cid)
        else:
            buckets["still failing"].append(cid)
    return buckets, b, c


def fmt_pct(x):
    return f"{100 * x:.0f}%"


def summary_table(overall, flows, k, title):
    rows = [f"### {title}", "", f"| Flow | Cases | pass@1 | pass^{k} |", "|---|---|---|---|"]
    for f, m in flows.items():
        rows.append(f"| {f} | {m['cases']} | {fmt_pct(m['pass@1'])} | {fmt_pct(m[f'pass^{k}'])} |")
    rows.append(f"| **All** | **{overall['cases']}** | **{fmt_pct(overall['pass@1'])}** | "
                f"**{fmt_pct(overall[f'pass^{k}'])}** |")
    return rows + [""]


def render(base_path, cand_path=None, min_fails=MIN_FAILS):
    bmeta, base = load(base_path)
    k = bmeta["k"]
    lines = [f"# Regression report", ""]
    bo, bf = metrics(base, k)
    if not cand_path:
        lines += summary_table(bo, bf, k, f"{bmeta['version']} ({bmeta['backend']}, k={k})")
        return "\n".join(lines), 0
    cmeta, cand = load(cand_path)
    assert cmeta["k"] == k, "baseline and candidate must use the same k"
    co, cf = metrics(cand, k)
    buckets, b, c = compare(base, cand, k, min_fails)
    v0, v1 = bmeta["version"], cmeta["version"]

    lines += [f"Baseline **{v0}** vs candidate **{v1}** · backend {cmeta['backend']} · "
              f"{co['cases']} cases × {k} runs · regression = passed {k}/{k} on {v0} and failed "
              f"at least {min_fails}/{k} on {v1}", ""]
    lines += ["| Bucket | Cases |", "|---|---|"]
    for name in ["regression", "watch", "fixed", "flaky", "still failing", "stable"]:
        ids = buckets.get(name, [])
        lines.append(f"| {name} | {len(ids)}{' — ' + ', '.join(ids) if ids and name != 'stable' else ''} |")
    lines += ["", f"**Verdict: {'BLOCK — ' + str(len(buckets['regression'])) + ' regression(s)' if buckets['regression'] else 'no regressions found'}**", ""]

    if buckets["regression"] or buckets["watch"]:
        lines += ["## What changed", "", f"| Case | {v0} answer | {v1} answer (first failing run) | Why it failed |",
                  "|---|---|---|---|"]
        for cid in buckets["regression"] + buckets["watch"]:
            old = b[cid][0]["transcript"]["answer"]
            bad = next(r for r in c[cid] if not r["passed"])
            lines.append(f"| {cid} ({k - sum(r['passed'] for r in c[cid])}/{k} failed) | {short(old)} | "
                         f"{short(bad['transcript']['answer'])} | {short(why_failed(bad), 140)} |")
        lines.append("")

    lines += summary_table(bo, bf, k, f"{v0} (baseline)")
    lines += summary_table(co, cf, k, f"{v1} (candidate)")
    return "\n".join(lines).replace("|  |", "| |"), len(buckets["regression"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("baseline")
    ap.add_argument("candidate", nargs="?")
    ap.add_argument("--min-fails", type=int, default=MIN_FAILS)
    ap.add_argument("--out", help="write markdown here (default reports/<names>.md)")
    ap.add_argument("--fail-on-regression", action="store_true", help="exit 1 if any regression (for CI)")
    a = ap.parse_args()
    md, n_reg = render(a.baseline, a.candidate, a.min_fails)
    stem = Path(a.baseline).stem + (f"_vs_{Path(a.candidate).stem}" if a.candidate else "")
    out = Path(a.out) if a.out else ROOT / "reports" / f"{stem}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(md)
    print(md)
    print(f"\n-> {out}")
    sys.exit(1 if a.fail_on_regression and n_reg else 0)


if __name__ == "__main__":
    main()
