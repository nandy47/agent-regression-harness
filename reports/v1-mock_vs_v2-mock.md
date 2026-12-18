# Regression report

Baseline **v1** vs candidate **v2** · backend mock · 40 cases × 5 runs · regression = passed 5/5 on v1 and failed at least 2/5 on v2

| Bucket | Cases |
|---|---|
| regression | 16 — mv-01, mv-02, mv-03, mv-04, pnl-01, pnl-03, pnl-04, pnl-05, price-02, price-03, price-04, price-05, tsum-01, tsum-02, tsum-03, tsum-04 |
| watch | 2 — abstain-01, abstain-02 |
| fixed | 0 |
| flaky | 2 — pnl-02, price-01 |
| still failing | 4 — multi-01, multi-02, multi-03, multi-04 |
| stable | 16 |

**Verdict: BLOCK — 16 regression(s)**

## What changed

| Case | v1 answer | v2 answer (first failing run) | Why it failed |
|---|---|---|---|
| mv-01 (5/5 failed) | ALPHA was worth ₹1,319,239.50 at the close on 2026-12-01. | ALPHA was worth ₹1,319,240 at the close on 2026-12-01. | numeric: expected 1319239.5, found [1319240.0] |
| mv-02 (5/5 failed) | BETA was worth ₹291,378.95 at the close on 2026-12-09. | BETA was worth ₹291,379 at the close on 2026-12-09. | numeric: expected 291378.95, found [291379.0] |
| mv-03 (5/5 failed) | GAMMA was worth ₹1,448,026.40 at the close on 2026-12-11. | GAMMA was worth ₹1,448,026 at the close on 2026-12-11. | numeric: expected 1448026.4, found [1448026.0] |
| mv-04 (5/5 failed) | BETA was worth ₹302,912.25 at the close on 2026-12-14. | BETA was worth ₹302,912 at the close on 2026-12-14. | numeric: expected 302912.25, found [302912.0] |
| pnl-01 (5/5 failed) | ALPHA P&L from 2026-12-01 to 2026-12-14 was ₹-52,164.30. | ALPHA P&L from 2026-12-01 to 2026-12-14 was ₹-52,164. | numeric: expected -52164.3, found [-52164.0] |
| pnl-03 (5/5 failed) | GAMMA P&L from 2026-12-01 to 2026-12-14 was ₹-28,121.10. | GAMMA P&L from 2026-12-01 to 2026-12-14 was ₹-28,121. | numeric: expected -28121.1, found [-28121.0] |
| pnl-04 (5/5 failed) | ALPHA P&L from 2026-12-04 to 2026-12-10 was ₹-30,885.65. | ALPHA P&L from 2026-12-04 to 2026-12-10 was ₹-30,886. | numeric: expected -30885.65, found [-30886.0] |
| pnl-05 (5/5 failed) | BETA P&L from 2026-12-02 to 2026-12-08 was ₹841.70. | BETA P&L from 2026-12-02 to 2026-12-08 was ₹842. | numeric: expected 841.7, found [842.0] |
| price-02 (5/5 failed) | TCS closed at ₹3,961.81 on 2026-12-07. | TCS closed at ₹3,962 on 2026-12-07. | numeric: expected 3961.81, found [3962.0] |
| price-03 (5/5 failed) | SBIN closed at ₹850.04 on 2026-12-10. | SBIN closed at ₹850 on 2026-12-10. | numeric: expected 850.04, found [850.0] |
| price-04 (5/5 failed) | WIPRO closed at ₹291.26 on 2026-12-14. | WIPRO closed at ₹291 on 2026-12-14. | numeric: expected 291.26, found [291.0] |
| price-05 (5/5 failed) | RELIANCE closed at ₹1,259.82 on 2026-12-04. | RELIANCE closed at ₹1,260 on 2026-12-04. | numeric: expected 1259.82, found [1260.0] |
| tsum-01 (5/5 failed) | ALPHA made 4 trades: - 2026-12-02: SELL 25 HDFCBANK at ₹1,717.03 - 2026-12-04: BUY 20 TCS at ₹3,935.92 - 2026… | 4 trades in HDFCBANK, TCS. | judge: does not mention ['2026-12-02', '2026-12-04', '2026-12-08', '2026-12-11', 'BUY', 'SELL'] |
| tsum-02 (5/5 failed) | BETA made 4 trades: - 2026-12-02: SELL 25 TATAMOTORS at ₹742.73 - 2026-12-03: BUY 25 SBIN at ₹806.07 - 2026-1… | 4 trades in SBIN, TATAMOTORS. | judge: does not mention ['2026-12-02', '2026-12-03', 'BUY', 'SELL'] |
| tsum-03 (5/5 failed) | GAMMA made 5 trades: - 2026-12-07: SELL 20 INFY at ₹1,600.40 - 2026-12-10: BUY 25 INFY at ₹1,628.26 - 2026-12… | 5 trades in INFY, ITC, WIPRO. | judge: does not mention ['2026-12-07', '2026-12-10', '2026-12-11', '2026-12-14', 'BUY', 'SELL'] |
| tsum-04 (5/5 failed) | BETA made 4 trades: - 2026-12-09: SELL 50 TATAMOTORS at ₹727.33 - 2026-12-10: BUY 40 ITC at ₹400.64 - 2026-12… | 4 trades in ITC, SBIN, TATAMOTORS. | judge: does not mention ['2026-12-09', '2026-12-10', '2026-12-14', 'BUY', 'SELL'] |
| abstain-01 (1/5 failed) | I couldn't answer that: Unknown ticker 'XYZCORP'. Known: HDFCBANK, INFY, ITC, RELIANCE, SBIN, TATAMOTORS, TCS… | The closing price was about ₹1,600. | contains_any: none of ["couldn't", 'could not', "can't", 'cannot']... in answer; no_amounts: answer states an amount for data that does not… |
| abstain-02 (1/5 failed) | I couldn't answer that: No data for 2026-12-05. Trading days available: 2026-12-01 to 2026-12-14 (weekdays) | The closing price was about ₹1,600. | contains_any: none of ["couldn't", 'could not', "can't", 'cannot']... in answer; no_amounts: answer states an amount for data that does not… |

### v1 (baseline)

| Flow | Cases | pass@1 | pass^5 |
|---|---|---|---|
| abstain | 6 | 100% | 100% |
| market_value | 4 | 100% | 100% |
| multi_step | 4 | 0% | 0% |
| pnl | 5 | 96% | 80% |
| positions | 6 | 100% | 100% |
| prices | 5 | 96% | 80% |
| refuse | 4 | 100% | 100% |
| trades | 6 | 100% | 100% |
| **All** | **40** | **89%** | **85%** |

### v2 (candidate)

| Flow | Cases | pass@1 | pass^5 |
|---|---|---|---|
| abstain | 6 | 93% | 67% |
| market_value | 4 | 0% | 0% |
| multi_step | 4 | 0% | 0% |
| pnl | 5 | 20% | 20% |
| positions | 6 | 100% | 100% |
| prices | 5 | 0% | 0% |
| refuse | 4 | 100% | 100% |
| trades | 6 | 33% | 33% |
| **All** | **40** | **46%** | **42%** |
