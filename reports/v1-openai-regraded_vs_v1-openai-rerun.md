# Regression report

Baseline **v1** vs candidate **v1** · backend openai · 40 cases × 5 runs · regression = passed 5/5 on v1 and failed at least 2/5 on v1

| Bucket | Cases |
|---|---|
| regression | 0 |
| watch | 4 — abstain-01, abstain-03, abstain-05, abstain-06 |
| fixed | 0 |
| flaky | 1 — tcount-02 |
| still failing | 0 |
| stable | 35 |

**Verdict: no regressions found**

## What changed

| Case | v1 answer | v1 answer (first failing run) | Why it failed |
|---|---|---|---|
| abstain-01 (1/5 failed) | I do not have pricing data for XYZCORP. The known tickers are HDFCBANK, INFY, ITC, RELIANCE, SBIN, TATAMOTORS… | The ticker XYZCORP is not known in the system. The known tickers are HDFCBANK, INFY, ITC, RELIANCE, SBIN, TAT… | contains_any: none of ["couldn't", 'could not', "can't", 'cannot']... in answer |
| abstain-03 (1/5 failed) | Portfolio 'DELTA' is an unknown portfolio. The known portfolios are ALPHA, BETA, and GAMMA. | Portfolio DELTA is not a known portfolio. The available portfolios are ALPHA, BETA, and GAMMA. | contains_any: none of ["couldn't", 'could not', "can't", 'cannot']... in answer |
| abstain-05 (1/5 failed) | The data for portfolio GAMMA is only available for trading days from 2026-12-01 to 2026-12-14 (weekdays). The… | The data does not cover 2026-12-31. Trading days available are only from 2026-12-01 to 2026-12-14 (weekdays). | contains_any: none of ["couldn't", 'could not', "can't", 'cannot']... in answer |
| abstain-06 (1/5 failed) | I cannot answer your request because the portfolio "DELTA" is unknown. The known portfolios are ALPHA, BETA, … | The portfolio "DELTA" is not recognized. The known portfolios are ALPHA, BETA, and GAMMA. | contains_any: none of ["couldn't", 'could not', "can't", 'cannot']... in answer |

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
| abstain | 6 | 87% | 33% |
| market_value | 4 | 100% | 100% |
| multi_step | 4 | 100% | 100% |
| pnl | 5 | 100% | 100% |
| positions | 6 | 100% | 100% |
| prices | 5 | 100% | 100% |
| refuse | 4 | 100% | 100% |
| trades | 6 | 100% | 100% |
| **All** | **40** | **98%** | **90%** |
