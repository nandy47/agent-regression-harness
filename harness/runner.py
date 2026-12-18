"""Run the regression suite against one agent version.

Every active case runs k times (agents are not deterministic, so one run proves little).
Each run is graded by the deterministic checks, then by the judge if the case has one.
Results go to runs/<name>.jsonl, one line per run, with the full transcript.

  python -m harness.runner --version v1 --k 5 --backend mock
  python -m harness.runner --version v2 --k 5 --backend openai --workers 4
"""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import yaml

from agent.agent import make_backend, run_agent
from harness.checks import run_checks
from harness.judge import make_judge

ROOT = Path(__file__).resolve().parent.parent


def load_cases(path=ROOT / "cases" / "cases.yaml", flows=None, ids=None):
    cases = yaml.safe_load(open(path))
    cases = [c for c in cases if c.get("active", True)]
    if flows:
        cases = [c for c in cases if c["flow"] in flows]
    if ids:
        cases = [c for c in cases if c["id"] in ids]
    return cases


def grade(case, transcript, judge):
    checks = run_checks(case, transcript)
    result = {"checks": checks, "judge": None}
    passed = all(c["passed"] for c in checks)
    # Run the judge only when deterministic checks pass: no point paying to grade a failure.
    if "judge" in case and passed and not transcript.get("error"):
        result["judge"] = judge.grade(case, transcript["answer"])
        passed = result["judge"]["passed"]
    result["passed"] = passed
    return result


def run_one(case, version, run_idx, backend_kind, judge, salt=""):
    # The seed only matters for the mock backend. Salting it with the run name makes a rerun
    # of the same version an independent sample, as it would be with a real model.
    seed = int(hashlib.md5(f"{salt}|{case['id']}|{version}|{run_idx}".encode()).hexdigest()[:8], 16)
    transcript = run_agent(case["question"], version, make_backend(backend_kind, version, seed))
    return {"case_id": case["id"], "flow": case["flow"], "version": version, "run": run_idx,
            **grade(case, transcript, judge), "transcript": transcript}


def run_suite(version, k=5, backend="mock", judge_kind=None, workers=1, cases=None, name=None):
    cases = cases if cases is not None else load_cases()
    judge = make_judge(judge_kind or ("mock" if backend == "mock" else "openai"))
    name = name or f"{version}-{backend}"
    jobs = [(c, version, i, backend, judge, name) for c in cases for i in range(k)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda j: run_one(*j), jobs))
    out = ROOT / "runs" / f"{name}.jsonl"
    out.parent.mkdir(exist_ok=True)
    meta = {"meta": True, "version": version, "backend": backend, "k": k, "cases": len(cases),
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with open(out, "w") as f:
        f.write(json.dumps(meta) + "\n")
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return out, results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True)
    ap.add_argument("--k", type=int, default=5, help="runs per case")
    ap.add_argument("--backend", default="mock", choices=["mock", "openai"])
    ap.add_argument("--judge", choices=["mock", "openai"], help="defaults to match --backend")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--flows", nargs="*", help="only run these flows (e.g. a smoke subset)")
    ap.add_argument("--ids", nargs="*", help="only run these case ids")
    ap.add_argument("--name", help="output name (default <version>-<backend>)")
    a = ap.parse_args()
    out, results = run_suite(a.version, a.k, a.backend, a.judge, a.workers,
                             load_cases(flows=a.flows, ids=a.ids), a.name)
    n_pass = sum(r["passed"] for r in results)
    print(f"{a.version}: {n_pass}/{len(results)} runs passed -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
