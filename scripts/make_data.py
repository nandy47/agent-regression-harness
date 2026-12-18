"""Generate the synthetic portfolio data the agent answers questions about.

Writes three CSVs to data/:
  prices.csv     date, ticker, close        (daily closes, Indian equities, INR)
  positions.csv  portfolio, ticker, quantity (opening holdings, before 2026-12-01)
  trades.csv     trade_id, date, portfolio, ticker, side, quantity, price

Seeded, so every run produces identical files. Run: python scripts/make_data.py
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
SEED = 7

TICKERS = {  # ticker -> starting price (INR)
    "INFY": 1620.0, "TCS": 3940.0, "HDFCBANK": 1710.0, "RELIANCE": 1285.0,
    "ITC": 412.0, "SBIN": 815.0, "TATAMOTORS": 742.0, "WIPRO": 296.0,
}
PORTFOLIOS = {  # portfolio -> tickers it holds at the start
    "ALPHA": ["INFY", "TCS", "HDFCBANK", "ITC"],
    "BETA": ["RELIANCE", "SBIN", "TATAMOTORS"],
    "GAMMA": ["WIPRO", "INFY", "SBIN", "ITC", "TCS"],
}


def trading_days(start: date, end: date) -> list[date]:
    days, d = [], start
    while d <= end:
        if d.weekday() < 5:  # Mon-Fri
            days.append(d)
        d += timedelta(days=1)
    return days


def main() -> None:
    rng = random.Random(SEED)
    DATA.mkdir(exist_ok=True)
    days = trading_days(date(2026, 12, 1), date(2026, 12, 14))

    # Prices: a small random walk per ticker, rounded to paise.
    prices: dict[tuple[str, str], float] = {}
    for ticker, p in TICKERS.items():
        for d in days:
            p = round(p * (1 + rng.gauss(0.0005, 0.012)), 2)
            prices[(d.isoformat(), ticker)] = p

    with open(DATA / "prices.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "ticker", "close"])
        for (d, t), p in sorted(prices.items()):
            w.writerow([d, t, f"{p:.2f}"])

    # Opening positions.
    with open(DATA / "positions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["portfolio", "ticker", "quantity"])
        for pf, tickers in PORTFOLIOS.items():
            for t in tickers:
                w.writerow([pf, t, rng.choice([50, 100, 150, 200, 250, 300])])

    # Trades: executed at that day's close, so a trade adds no P&L on its own day.
    trades = []
    for i in range(18):
        pf = rng.choice(list(PORTFOLIOS))
        t = rng.choice(PORTFOLIOS[pf] if rng.random() < 0.8 else list(TICKERS))
        d = rng.choice(days[1:]).isoformat()
        side = "BUY" if rng.random() < 0.6 or t not in PORTFOLIOS[pf] else "SELL"
        qty = rng.choice([10, 20, 25, 40, 50])
        trades.append([d, pf, t, side, qty, f"{prices[(d, t)]:.2f}"])
    trades.sort()

    with open(DATA / "trades.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trade_id", "date", "portfolio", "ticker", "side", "quantity", "price"])
        for i, row in enumerate(trades, start=1):
            w.writerow([f"T{i:03d}"] + row)

    print(f"Wrote {len(prices)} prices, {sum(map(len, PORTFOLIOS.values()))} positions, "
          f"{len(trades)} trades to {DATA}")


if __name__ == "__main__":
    main()
