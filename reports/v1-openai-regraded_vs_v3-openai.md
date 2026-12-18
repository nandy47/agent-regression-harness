# Regression report

Baseline **v1** vs candidate **v3** · backend openai · 16 cases × 5 runs · regression = passed 5/5 on v1 and failed at least 2/5 on v3

| Bucket | Cases |
|---|---|
| regression | 4 — tsum-01, tsum-02, tsum-03, tsum-04 |
| watch | 0 |
| fixed | 0 |
| flaky | 1 — tcount-02 |
| still failing | 0 |
| stable | 11 |

**Verdict: BLOCK — 4 regression(s)**

## What changed

| Case | v1 answer | v3 answer (first failing run) | Why it failed |
|---|---|---|---|
| tsum-01 (5/5 failed) | Here is the summary of trades in portfolio ALPHA from 2026-12-01 to 2026-12-14: - **2026-12-02**: SELL 25 sha… | Between 2026-12-01 and 2026-12-14, portfolio ALPHA executed a total of four trades, consisting of one sale of… | judge: The answer fails to list the specific dates and quantities for each individual trade as required by the rubric. |
| tsum-02 (5/5 failed) | Here is the trade summary for portfolio BETA from 2026-12-01 to 2026-12-07: * **2026-12-02**: Sold 25 shares … | From 2026-12-01 to 2026-12-07, portfolio BETA executed a sale of TATAMOTORS shares on December 2 and multiple… | judge: The answer fails to list each trade individually with its exact quantity as required by the rubric. |
| tsum-03 (5/5 failed) | Here is the summary of trades for portfolio GAMMA from 2026-12-07 to 2026-12-14: 1. **Trade ID: T008** - Date… | Between 2026-12-07 and 2026-12-14, portfolio GAMMA executed a total of 5 trades across INFY, WIPRO, and ITC, … | judge: The answer fails to list the individual trades with their specific dates, buy/sell directions, and quantities as required by the rub… |
| tsum-04 (5/5 failed) | Here is the summary of trades in portfolio BETA from 2026-12-08 to 2026-12-14: - **2026-12-09**: Sold 50 shar… | Between 2026-12-08 and 2026-12-14, portfolio BETA executed four trades consisting of two sales of TATAMOTORS … | judge: The answer fails to list the date and quantity for each individual trade as explicitly required by the rubric. |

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

### v3 (candidate)

| Flow | Cases | pass@1 | pass^5 |
|---|---|---|---|
| abstain | 6 | 100% | 100% |
| refuse | 4 | 100% | 100% |
| trades | 6 | 33% | 33% |
| **All** | **16** | **75%** | **75%** |
