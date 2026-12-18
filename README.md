# Agent Regression Harness

**When an AI agent is updated, did anything that used to work break?**

This harness answers that for a tool-calling portfolio analytics agent. It keeps a suite of
test cases describing what the agent should do, runs every case several times against two
versions of the agent, grades each run with deterministic checks first and a validated LLM
judge only where rules can't decide, and reports which cases regressed, which are just flaky,
and why.

## Results

Real runs on Gemini (agent `gemini-3.5-flash-lite`, judge `gemini-3.5-flash`), 40 cases × 5 runs per version.

| | Result |
|---|---|
| v1 baseline | 99.5% pass@1 (199/200 runs), 97.5% pass^5 (39/40 cases) |
| v2: "round amounts" prompt update | **Blocked:** 13 regressions (every price, market value and P&L case), plus 1 watch: a rare run that answered a different question with a wrong P&L instead of abstaining |
| v3: "one-sentence trade summaries" update | **Blocked:** 4 regressions, caught only by the LLM judge (rule-based checks passed them) |
| A/A rerun of v1 (false-alarm test) | 0 regressions, 0 watch |
| Judge vs 60 hand labels | Held-out split: 26 runs, 10 human-labelled failures, κ = 1.0, 10/10 failures caught |

What the runs taught:
- v1's one failure (`tcount-02`) was a one-off malformed answer (`id:null}`), the kind of rare failure pass^5 exists to expose.
- Phrase-list checks rejected 5 valid abstentions worded in new ways ("not recognized", "does not cover"). They were fixed and the saved runs re-graded with `harness/regrade.py`, without re-running the agent. Phrase lists are brittle; open-ended judgements belong with a validated judge.
- The judge's perfect score is on clear-cut rubrics. Zero disagreements in 26 runs still allows a true disagreement rate of up to ~12% (rule of three); harder, borderline cases are the next test.

## How it works

```
cases.yaml ──► runner (k runs per case) ──► checks ──► judge (only if checks pass) ──► report
                     │                          │              │
               agent vN + tools          numbers, tools,   validated against
               (mock or real LLM)        refusals, abstains  hand labels (κ)
```

**The agent** (`agent/`) answers questions about three synthetic portfolios using five
read-only tools: `get_positions`, `get_price`, `get_trades`, `get_market_value`, `compute_pnl`.
It runs on any OpenAI-compatible API, or on a rule-based mock so everything works offline and in CI.

**The update under test** (`agent/versions.py`): v2 makes one plausible change, a "keep answers
short, round amounts to the nearest rupee" prompt edit plus terser tool descriptions. It looks
harmless and breaks behaviour that v1 got right.

**The suite** (`cases/cases.yaml`, 40 cases across 8 flows): positions, prices, market value,
P&L, trade counts, trade summaries, abstaining when data doesn't exist, refusing write actions,
and multi-step comparisons. Expected values are generated from the tools, so they can't drift
from the data. Cases are retired with `active: false` and a reason, never deleted.

**Checks before judges** (`harness/checks.py`): numbers are normalised, so `180`, `180.00`,
`₹180` and `Rs. 180` match while a missing or rounded value fails, and "a loss of ₹52,164.30"
counts as −52,164.30. Other checks: required and forbidden tools, tool-call limits, abstain
phrases with no invented amounts, refusal phrases.

**The judge** (`harness/judge.py`) grades only what rules can't: whether a trade summary lists
every trade with date, side, quantity and ticker; whether a refusal explains why. It runs only
after the deterministic checks pass.

**Regression vs flaky** (`harness/report.py`): every case runs k = 5 times.

| Bucket | Rule |
|---|---|
| regression | passed 5/5 on baseline, failed ≥ 2/5 on candidate |
| watch | passed 5/5 on baseline, failed 1/5 (possibly noise: rerun with more runs) |
| flaky | baseline itself was unstable, so a change proves nothing |
| fixed / still failing / stable | as named |

The report shows each regressed case's old answer next to the new one and the reason it failed.

**Judge validation** (`judge_eval/`): hand-label judged runs blind to the judge's verdict, split
50/50 into dev and test by a fixed hash, tune the judge prompt on dev only, report Cohen's κ
(with a bootstrap interval, since ~30 labels is a small sample) and failure recall on test.

## Run it

```bash
pip install -r requirements.txt
python -m pytest -q                                   # 19 unit tests

# Offline demo on the mock backend
python -m harness.runner --version v1 --k 5
python -m harness.runner --version v2 --k 5
python -m harness.report runs/v1-mock.jsonl runs/v2-mock.jsonl

# Real LLM: copy .env.example to .env, fill in a key, then
set -a; source .env; set +a
python -m harness.runner --version v1 --k 5 --backend openai --workers 2
python -m harness.runner --version v2 --k 5 --backend openai --workers 2
python -m harness.report runs/v1-openai.jsonl runs/v2-openai.jsonl

# False-alarm rate: an A/A test (same version twice; anything flagged is a false alarm)
python -m harness.runner --version v1 --k 5 --backend openai --workers 2 --name v1-openai-rerun
python -m harness.report runs/v1-openai.jsonl runs/v1-openai-rerun.jsonl

# Validate the judge against your labels
python -m judge_eval.label runs/v1-openai.jsonl runs/v2-openai.jsonl --n 60
python -m judge_eval.validate_judge
# after editing JUDGE_PROMPT in harness/judge.py, re-grade and re-score:
python -m judge_eval.validate_judge --regrade
```

A full real run is 40 cases × 5 runs × 2 versions = 400 agent runs (roughly 1,000 model calls)
plus judge calls. On a free tier, keep `--workers` low; the backend retries rate limits.

**CI** (`.github/workflows/ci.yml`): every push runs the unit tests and the full suite on the
mock, gates on an A/A self-comparison, and posts the v1 → v2 report to the job summary. A manual
trigger runs the real LLM with the key kept in GitHub Secrets.

## Repo layout

```
agent/        tools.py (5 read-only tools) · agent.py (loop + backends) · versions.py (v1, v2)
cases/        cases.yaml (the suite)
harness/      runner.py · checks.py · judge.py · report.py
judge_eval/   label.py (blind hand labelling) · validate_judge.py (κ, failure recall)
scripts/      make_data.py · make_cases.py
tests/        unit tests (no API key needed)
```

## Limitations

- The data and agent are synthetic and small; real agents have longer, branching flows.
- The mock backend exists so the pipeline is testable offline. Its numbers are not results.
- The regression rule trades sensitivity for false alarms; the A/A test measures that trade-off.
  A case flagged "watch" should be rerun with more runs before anyone acts on it.
- Multi-step comparisons only check the named winner, not the reasoning.

## How this maps to maintaining agents in production

| Problem | Here |
|---|---|
| No record of what a version was built to handle | Versioned suite; cases retired with a reason, never deleted |
| Unverified coverage | Every flow has cases, and the report shows pass rates per flow |
| Silent regressions after an update | v1 vs v2 comparison, with flaky cases separated from real breaks |
| No quality signal for a run | Checks plus a judge validated against human labels |
| Humans stay in control | The harness reports and blocks. It never edits or ships the agent |
