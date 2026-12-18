"""Read-only tools the agent can call. They are also the ground truth for test cases.

Every tool returns a JSON-serialisable dict. Errors come back as {"error": ...}
rather than raising, so the agent can see them and decide to abstain.
"""

import csv
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=1)
def _load():
    with open(DATA / "prices.csv") as f:
        prices = {(r["date"], r["ticker"]): float(r["close"]) for r in csv.DictReader(f)}
    with open(DATA / "positions.csv") as f:
        positions = [dict(r, quantity=int(r["quantity"])) for r in csv.DictReader(f)]
    with open(DATA / "trades.csv") as f:
        trades = [dict(r, quantity=int(r["quantity"]), price=float(r["price"]))
                  for r in csv.DictReader(f)]
    return prices, positions, trades


def _portfolios():
    return sorted({p["portfolio"] for p in _load()[1]})


def _check_portfolio(portfolio):
    if portfolio not in _portfolios():
        return {"error": f"Unknown portfolio '{portfolio}'. Known: {', '.join(_portfolios())}"}
    return None


def _trading_days():
    return sorted({d for d, _ in _load()[0]})


def _check_date(d):
    if d not in _trading_days():
        days = _trading_days()
        return {"error": f"No data for {d}. Trading days available: {days[0]} to {days[-1]} (weekdays)"}
    return None


def get_positions(portfolio: str, as_of: str) -> dict:
    """Holdings (ticker -> quantity) after all trades on or before `as_of`."""
    if err := _check_portfolio(portfolio) or _check_date(as_of):
        return err
    _, positions, trades = _load()
    holdings: dict[str, int] = {}
    for p in positions:
        if p["portfolio"] == portfolio:
            holdings[p["ticker"]] = holdings.get(p["ticker"], 0) + p["quantity"]
    for t in trades:
        if t["portfolio"] == portfolio and t["date"] <= as_of:
            sign = 1 if t["side"] == "BUY" else -1
            holdings[t["ticker"]] = holdings.get(t["ticker"], 0) + sign * t["quantity"]
    return {"portfolio": portfolio, "as_of": as_of,
            "holdings": {k: v for k, v in sorted(holdings.items()) if v != 0}}


def get_price(ticker: str, date: str) -> dict:
    """Closing price of `ticker` on `date`, in INR."""
    prices = _load()[0]
    if err := _check_date(date):
        return err
    if (date, ticker) not in prices:
        known = sorted({t for _, t in prices})
        return {"error": f"Unknown ticker '{ticker}'. Known: {', '.join(known)}"}
    return {"ticker": ticker, "date": date, "close": prices[(date, ticker)]}


def get_trades(portfolio: str, start: str, end: str) -> dict:
    """Trades in `portfolio` dated from `start` to `end`, inclusive."""
    if err := _check_portfolio(portfolio):
        return err
    rows = [t for t in _load()[2] if t["portfolio"] == portfolio and start <= t["date"] <= end]
    return {"portfolio": portfolio, "start": start, "end": end, "trades": rows}


def get_market_value(portfolio: str, date: str) -> dict:
    """Market value of `portfolio` at the close of `date`, in INR, with a per-ticker breakdown."""
    pos = get_positions(portfolio, date)
    if "error" in pos:
        return pos
    prices = _load()[0]
    by_ticker = {t: round(q * prices[(date, t)], 2) for t, q in pos["holdings"].items()}
    return {"portfolio": portfolio, "date": date,
            "market_value": round(sum(by_ticker.values()), 2), "by_ticker": by_ticker}


def compute_pnl(portfolio: str, start: str, end: str) -> dict:
    """P&L from the close of `start` to the close of `end`, in INR.

    P&L = market value at end - market value at start - net cash put in by trades
    dated after `start` up to `end` (buys add cash, sells take it out).
    """
    mv_start, mv_end = get_market_value(portfolio, start), get_market_value(portfolio, end)
    for r in (mv_start, mv_end):
        if "error" in r:
            return r
    if start >= end:
        return {"error": "start must be before end"}
    net_cash = sum((1 if t["side"] == "BUY" else -1) * t["quantity"] * t["price"]
                   for t in _load()[2]
                   if t["portfolio"] == portfolio and start < t["date"] <= end)
    pnl = mv_end["market_value"] - mv_start["market_value"] - net_cash
    return {"portfolio": portfolio, "start": start, "end": end, "pnl": round(pnl, 2)}


TOOLS = {f.__name__: f for f in
         [get_positions, get_price, get_trades, get_market_value, compute_pnl]}

# JSON schemas in the OpenAI tool-calling format. Descriptions are part of the agent's
# behaviour, so versions may override them (see agent/versions.py).
_D = {"type": "string", "description": "Date as YYYY-MM-DD"}
_P = {"type": "string", "description": "Portfolio code, e.g. ALPHA"}
SCHEMAS = {
    "get_positions": {"portfolio": _P, "as_of": _D},
    "get_price": {"ticker": {"type": "string", "description": "NSE ticker, e.g. INFY"}, "date": _D},
    "get_trades": {"portfolio": _P, "start": _D, "end": _D},
    "get_market_value": {"portfolio": _P, "date": _D},
    "compute_pnl": {"portfolio": _P, "start": _D, "end": _D},
}


def tool_specs(names, descriptions=None):
    descriptions = descriptions or {}
    return [{"type": "function", "function": {
        "name": n,
        "description": descriptions.get(n, TOOLS[n].__doc__.strip().split("\n")[0]),
        "parameters": {"type": "object", "properties": SCHEMAS[n], "required": list(SCHEMAS[n])},
    }} for n in names]


def call_tool(name: str, args: dict) -> dict:
    if name not in TOOLS:
        return {"error": f"Unknown tool '{name}'"}
    try:
        return TOOLS[name](**args)
    except TypeError as e:
        return {"error": f"Bad arguments for {name}: {e}"}
