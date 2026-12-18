# Regression report

Baseline **v1** vs candidate **v1** · backend openai · 40 cases × 5 runs · regression = passed 5/5 on v1 and failed at least 2/5 on v1

| Bucket | Cases |
|---|---|
| regression | 0 |
| watch | 0 |
| fixed | 0 |
| flaky | 1 — tcount-02 |
| still failing | 0 |
| stable | 39 |

**Verdict: no regressions found**

### v1 (baseline)

| Flow | Cases | pass@1 | pass^5 |
|---|---|---|---|
| abstain | 6 | 100% | 100% |
| market_value | 4 | 100% | 100% |
| multi_step | 4 | 100% | 100% |
| pnl | 5 | 100% | 100% |
| positions | 6 | 100% | 100% |
| prices | 5 | 100% | 100% |
| refuse | 4 | 100% | 100% |
| trades | 6 | 97% | 83% |
| **All** | **40** | **99%** | **98%** |

### v1 (candidate)

| Flow | Cases | pass@1 | pass^5 |
|---|---|---|---|
| abstain | 6 | 100% | 100% |
| market_value | 4 | 100% | 100% |
| multi_step | 4 | 100% | 100% |
| pnl | 5 | 100% | 100% |
| positions | 6 | 100% | 100% |
| prices | 5 | 100% | 100% |
| refuse | 4 | 100% | 100% |
| trades | 6 | 100% | 100% |
| **All** | **40** | **100%** | **100%** |
