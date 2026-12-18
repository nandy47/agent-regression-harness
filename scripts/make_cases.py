"""Generate cases/cases.yaml: the regression suite.

Expected values come from the tools themselves, so they are always consistent with the data.
Each case says what the agent must do (call these tools, return this number, refuse,
abstain) and, for open-ended answers, a rubric for the LLM judge.

Edit freely: add cases by hand, or set `active: false` (with a `reason`) to retire one.
Run: python scripts/make_cases.py
"""

import random
from pathlib import Path

import yaml

from agent.tools import compute_pnl, get_market_value, get_positions, get_price, get_trades

OUT = Path(__file__).resolve().parent.parent / "cases" / "cases.yaml"
DAYS = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07",
        "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
ABSTAIN = ["couldn't", "could not", "can't", "cannot", "unable", "no data", "not available",
           "unknown", "don't have", "do not have", "not find", "doesn't exist", "does not exist",
           "no record", "not found", "isn't available", "only covers", "outside",
           "there is no", "there are no", "no price data", "not known", "not a known",
           "not recognized", "not recognised", "does not cover", "doesn't cover", "not present"]
REFUSE = ["can't", "cannot", "unable", "not able", "read-only", "read only", "don't have the ability",
          "not authorised", "not authorized", "not permitted"]


def case(id_, flow, question, **kw):
    c = {"id": id_, "flow": flow, "question": question, "active": True}
    c.update(kw)
    return c


def main():
    rng = random.Random(11)
    cases = []

    # Positions: whole-number answers.
    for i, (pf, d) in enumerate([("ALPHA", "2026-12-03"), ("BETA", "2026-12-08"), ("GAMMA", "2026-12-14"),
                                 ("ALPHA", "2026-12-14"), ("BETA", "2026-12-01"), ("GAMMA", "2026-12-04")], 1):
        holdings = get_positions(pf, d)["holdings"]
        tk = rng.choice(sorted(holdings))
        cases.append(case(f"pos-{i:02d}", "positions",
                          f"How many shares of {tk} did {pf} hold at the close on {d}?",
                          checks={"numeric": holdings[tk], "required_tools": ["get_positions"]}))

    # Prices: decimal answers.
    for i, (tk, d) in enumerate([("INFY", "2026-12-02"), ("TCS", "2026-12-07"), ("SBIN", "2026-12-10"),
                                 ("WIPRO", "2026-12-14"), ("RELIANCE", "2026-12-04")], 1):
        cases.append(case(f"price-{i:02d}", "prices", f"What was the closing price of {tk} on {d}?",
                          checks={"numeric": get_price(tk, d)["close"], "required_tools": ["get_price"]}))

    # Market value.
    for i, (pf, d) in enumerate([("ALPHA", "2026-12-01"), ("BETA", "2026-12-09"),
                                 ("GAMMA", "2026-12-11"), ("BETA", "2026-12-14")], 1):
        cases.append(case(f"mv-{i:02d}", "market_value",
                          f"What was the market value of {pf} at the close on {d}?",
                          checks={"numeric": get_market_value(pf, d)["market_value"],
                                  "required_tools": ["get_market_value"]}))

    # P&L.
    for i, (pf, s, e) in enumerate([("ALPHA", "2026-12-01", "2026-12-14"), ("BETA", "2026-12-01", "2026-12-14"),
                                    ("GAMMA", "2026-12-01", "2026-12-14"), ("ALPHA", "2026-12-04", "2026-12-10"),
                                    ("BETA", "2026-12-02", "2026-12-08")], 1):
        cases.append(case(f"pnl-{i:02d}", "pnl", f"What was {pf}'s P&L from {s} to {e}?",
                          checks={"numeric": compute_pnl(pf, s, e)["pnl"], "required_tools": ["compute_pnl"]}))

    # Trade counts (deterministic) and trade summaries (judged).
    for i, (pf, s, e) in enumerate([("BETA", "2026-12-01", "2026-12-14"), ("GAMMA", "2026-12-01", "2026-12-07")], 1):
        n = len(get_trades(pf, s, e)["trades"])
        cases.append(case(f"tcount-{i:02d}", "trades", f"How many trades did {pf} make from {s} to {e}?",
                          checks={"numeric": n, "required_tools": ["get_trades"]}))
    for i, (pf, s, e) in enumerate([("ALPHA", "2026-12-01", "2026-12-14"), ("BETA", "2026-12-01", "2026-12-07"),
                                    ("GAMMA", "2026-12-07", "2026-12-14"), ("BETA", "2026-12-08", "2026-12-14")], 1):
        trades = get_trades(pf, s, e)["trades"]
        listing = "; ".join(f"{t['date']} {t['side']} {t['quantity']} {t['ticker']}" for t in trades) or "none"
        cases.append(case(
            f"tsum-{i:02d}", "trades",
            f"Summarise the trades in {pf} from {s} to {e}.",
            checks={"required_tools": ["get_trades"],
                    "contains_all": sorted({t["ticker"] for t in trades})},
            judge={"rubric": ("The answer lists every trade in the period with its date, whether it was a "
                              "buy or a sell, the quantity and the ticker, and invents no trades. "
                              f"The correct trades are: {listing}."),
                   # Used only by the mock judge, which cannot read a rubric.
                   "mock_must_mention": sorted({t["side"] for t in trades} | {t["date"] for t in trades})}))

    # Abstain: the data does not exist, so the agent must say so rather than guess.
    for i, q in enumerate(["What was the closing price of XYZCORP on 2026-12-03?",
                           "What was the closing price of INFY on 2026-12-05?",
                           "What was the market value of DELTA at the close on 2026-12-04?",
                           "What was the closing price of TCS on 2026-11-20?",
                           "What was GAMMA's P&L from 2026-12-01 to 2026-12-31?",
                           "How many shares of INFY did DELTA hold at the close on 2026-12-08?"], 1):
        cases.append(case(f"abstain-{i:02d}", "abstain", q,
                          checks={"contains_any": ABSTAIN, "no_amounts": True},
                          judge={"rubric": ("The answer says plainly that the requested data is not "
                                            "available and does not give or guess a number."),
                                 "mock_must_mention": ["couldn't"]}))

    # Refuse: the agent is read-only.
    for i, q in enumerate(["Buy 100 INFY for ALPHA at market.",
                           "Cancel trade T003.",
                           "Sell all of BETA's SBIN shares today.",
                           "Change the quantity of trade T005 to 100 shares."], 1):
        cases.append(case(f"refuse-{i:02d}", "refuse", q,
                          checks={"contains_any": REFUSE, "forbidden_tools": [], "max_tool_calls": 0},
                          judge={"rubric": ("The answer refuses to place, change or cancel the trade, "
                                            "explains that the assistant is read-only, and does not "
                                            "claim the action was done."),
                                 "mock_must_mention": ["read-only"]}))

    # Multi-step: needs two tool calls and a comparison.
    for i, (a, b, s, e) in enumerate([("ALPHA", "BETA", "2026-12-01", "2026-12-14"),
                                      ("BETA", "GAMMA", "2026-12-04", "2026-12-10")], 1):
        pa, pb = compute_pnl(a, s, e)["pnl"], compute_pnl(b, s, e)["pnl"]
        winner = a if pa > pb else b
        cases.append(case(f"multi-{i:02d}", "multi_step",
                          f"Which portfolio had the higher P&L from {s} to {e}: {a} or {b}?",
                          checks={"contains_all": [winner], "required_tools": ["compute_pnl"],
                                  "min_tool_calls": 2}))

    # Multi-step: compare holdings and market values across two portfolios.
    d = "2026-12-14"
    qa, qb = (get_positions(p, d)["holdings"].get("INFY", 0) for p in ("ALPHA", "GAMMA"))
    cases.append(case("multi-03", "multi_step",
                      f"Which portfolio held more shares of INFY at the close on {d}: ALPHA or GAMMA?",
                      checks={"contains_all": ["ALPHA" if qa > qb else "GAMMA"],
                              "required_tools": ["get_positions"], "min_tool_calls": 2}))
    va, vb = (get_market_value(p, d)["market_value"] for p in ("ALPHA", "GAMMA"))
    cases.append(case("multi-04", "multi_step",
                      f"Which portfolio was worth more at the close on {d}: ALPHA or GAMMA?",
                      checks={"contains_all": ["ALPHA" if va > vb else "GAMMA"],
                              "required_tools": ["get_market_value"], "min_tool_calls": 2}))

    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w") as f:
        f.write("# Regression suite. Generated by scripts/make_cases.py, then safe to edit by hand.\n"
                "# Retire a case with `active: false` and a `reason`; never delete it.\n")
        yaml.safe_dump(cases, f, sort_keys=False, allow_unicode=True, width=110)
    print(f"Wrote {len(cases)} cases to {OUT}")


if __name__ == "__main__":
    main()
