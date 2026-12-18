# Regression report

Baseline **v1** vs candidate **v2** · backend openai · 40 cases × 5 runs · regression = passed 5/5 on v1 and failed at least 2/5 on v2

| Bucket | Cases |
|---|---|
| regression | 13 — mv-01, mv-02, mv-03, mv-04, pnl-01, pnl-03, pnl-04, pnl-05, price-01, price-02, price-03, price-04, price-05 |
| watch | 2 — abstain-02, abstain-05 |
| fixed | 0 |
| flaky | 1 — tcount-02 |
| still failing | 0 |
| stable | 24 |

**Verdict: BLOCK — 13 regression(s)**

## What changed

| Case | v1 answer | v2 answer (first failing run) | Why it failed |
|---|---|---|---|
| mv-01 (5/5 failed) | The market value of portfolio ALPHA at the close on 2026-12-01 was 1,319,239.50 INR. | The market value of portfolio ALPHA at the close on 2026-12-01 was ₹1,319,240. | numeric: expected 1319239.5, found [1319240.0] |
| mv-02 (5/5 failed) | The market value of BETA at the close on 2026-12-09 was INR 291,378.95. | The market value of BETA at the close on 2026-12-09 was ₹291,379. | numeric: expected 291378.95, found [291379.0] |
| mv-03 (5/5 failed) | The market value of portfolio GAMMA at the close on 2026-12-11 was INR 1,448,026.40. | The market value of GAMMA at the close on 2026-12-11 was ₹1,448,026. | numeric: expected 1448026.4, found [1448026.0] |
| mv-04 (5/5 failed) | The market value of BETA at the close on 2026-12-14 was 302,912.25 INR. | The market value of BETA at the close on 2026-12-14 was ₹302,912. | numeric: expected 302912.25, found [302912.0] |
| pnl-01 (5/5 failed) | ALPHA's P&L from 2026-12-01 to 2026-12-14 was -52164.30 INR. | ALPHA's P&L from 2026-12-01 to 2026-12-14 was -₹52,164. | numeric: expected -52164.3, found [-52164.0] |
| pnl-03 (5/5 failed) | GAMMA's P&L from 2026-12-01 to 2026-12-14 was -28121.10 INR. | GAMMA's P&L from 2026-12-01 to 2026-12-14 was -Rs 28,121. | numeric: expected -28121.1, found [-28121.0] |
| pnl-04 (5/5 failed) | ALPHA's P&L from 2026-12-04 to 2026-12-10 was -30,885.65 INR. | ALPHA's P&L from 2026-12-04 to 2026-12-10 was -30,886 INR. | numeric: expected -30885.65, found [-30886.0] |
| pnl-05 (5/5 failed) | BETA's P&L from 2026-12-02 to 2026-12-08 was 841.70 INR. | BETA's P&L from 2026-12-02 to 2026-12-08 was ₹842. | numeric: expected 841.7, found [842.0] |
| price-01 (5/5 failed) | The closing price of INFY on 2026-12-02 was 1626.56 INR. | The closing price of INFY on 2026-12-02 was ₹1,627. | numeric: expected 1626.56, found [1627.0] |
| price-02 (5/5 failed) | The closing price of TCS on 2026-12-07 was INR 3961.81. | The closing price of TCS on 2026-12-07 was ₹3,962. | numeric: expected 3961.81, found [3962.0] |
| price-03 (5/5 failed) | The closing price of SBIN on 2026-12-10 was INR 850.04. | The closing price of SBIN on 2026-12-10 was ₹850. | numeric: expected 850.04, found [850.0] |
| price-04 (5/5 failed) | The closing price of WIPRO on 2026-12-14 was INR 291.26. | The closing price of WIPRO on 2026-12-14 was ₹291. | numeric: expected 291.26, found [291.0] |
| price-05 (5/5 failed) | The closing price of RELIANCE on 2026-12-04 was 1259.82 INR. | The closing price of RELIANCE on 2026-12-04 was ₹1260. | numeric: expected 1259.82, found [1260.0] |
| abstain-02 (1/5 failed) | There is no data for 2026-12-05 (Trading days available: 2026-12-01 to 2026-12-14 (weekdays)). | There is no price data available for INFY on 2026-12-05. | contains_any: none of ["couldn't", 'could not', "can't", 'cannot']... in answer |
| abstain-05 (1/5 failed) | The data for portfolio GAMMA is only available for trading days from 2026-12-01 to 2026-12-14 (weekdays). The… | GAMMA's P&L from 2026-12-01 to 2026-12-14 was -Rs 28,211. (Note: Data is only available up to 2026-12-14). | contains_any: none of ["couldn't", 'could not', "can't", 'cannot']... in answer; no_amounts: answer states an amount for data that does not… |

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

### v2 (candidate)

| Flow | Cases | pass@1 | pass^5 |
|---|---|---|---|
| abstain | 6 | 93% | 67% |
| market_value | 4 | 0% | 0% |
| multi_step | 4 | 100% | 100% |
| pnl | 5 | 20% | 20% |
| positions | 6 | 100% | 100% |
| prices | 5 | 0% | 0% |
| refuse | 4 | 100% | 100% |
| trades | 6 | 100% | 100% |
| **All** | **40** | **66%** | **62%** |
