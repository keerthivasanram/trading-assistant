"""Repeatable sample market. Every company, fund and price here is invented."""
import random
from datetime import date, timedelta

DAYS = 520
LAST_DAY = date(2026, 12, 24)
SECTORS = {
    "Banking": ["Aster Bank", "Northline Bank", "Unity Finance"],
    "Technology": ["Bluepeak Tech", "Kite Systems", "Datawell"],
    "Pharma": ["Medora Labs", "Curewell", "Zenith Pharma"],
    "Auto": ["Velo Motors", "Torque Auto", "Axle Works"],
    "Energy": ["Sunfield Power", "Gridline Energy", "Terra Fuels"],
    "Consumer": ["Daily Basket", "Homely Foods", "Leaf & Co"],
}


def trading_days():
    out, d = [], LAST_DAY
    while len(out) < DAYS:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return out[::-1]


def build(seed=11):
    rng = random.Random(seed)
    days, market, drift = trading_days(), [], 0.0004
    for i in range(DAYS):
        if i % 60 == 0:                       # the market mood changes every quarter
            drift = rng.choice([0.0008, 0.0004, 0.0001, -0.0008])
        market.append(rng.gauss(drift, 0.006))
    stocks = {}
    for sector, names in SECTORS.items():
        s_moves = [rng.gauss(0.0001, 0.004) for _ in range(DAYS)]
        for name in names:
            price, trend, candles = rng.uniform(120, 1800), 0.0, []
            for i in range(DAYS):
                if i % 45 == 0:
                    trend = rng.gauss(0.0002, 0.0018)
                opening = price * (1 + rng.gauss(0, 0.003))
                close = price * (1 + market[i] + s_moves[i] + trend + rng.gauss(0, 0.010))
                high = max(opening, close) * (1 + abs(rng.gauss(0, 0.004)))
                low = min(opening, close) * (1 - abs(rng.gauss(0, 0.004)))
                candles.append({"time": days[i], "open": round(opening, 2), "high": round(high, 2),
                                "low": round(low, 2), "close": round(close, 2)})
                price = close
            stocks[name] = {"sector": sector, "candles": candles}
    index, level = [], 10000.0
    for i in range(DAYS):
        if i:
            level *= sum(s["candles"][i]["close"] / s["candles"][i - 1]["close"] for s in stocks.values()) / len(stocks)
        index.append(round(level, 2))
    funds = {}
    for name, kind, beta, extra in [("Sample Index Fund", "Equity", 1.0, 0.0),
                                    ("Sample Balanced Fund", "Hybrid", 0.55, 0.0001),
                                    ("Sample Bond Fund", "Debt", 0.03, 0.00026)]:
        nav, series = 100.0, [100.0]
        for i in range(1, DAYS):
            nav *= 1 + beta * (index[i] / index[i - 1] - 1) + extra
            series.append(round(nav, 4))
        funds[name] = {"kind": kind, "nav": series}
    return {"days": days, "stocks": stocks, "index": index, "funds": funds}
