"""MTF (margin trading facility): the broker lends part of the purchase and charges daily interest."""
from datetime import date

INTEREST, MAINTENANCE = 14.6, 0.25       # % a year; minimum own share of the position's value


def position(entry, price, qty, leverage, days, rate=INTEREST):
    if min(entry, price, qty) <= 0 or leverage < 1 or days < 0 or rate < 0:
        raise ValueError("Enter positive prices and quantity, leverage of 1 or more, and days of 0 or more.")
    bought, now = entry * qty, price * qty
    own = bought / leverage
    loan = bought - own
    interest = loan * rate / 100 * days / 365
    equity = now - loan - interest
    call_price = (loan + interest) / (qty * (1 - MAINTENANCE)) if loan else 0
    return {"value": round(now, 2), "own": round(own, 2), "loan": round(loan, 2), "interest": round(interest, 2),
            "gross": round(now - bought, 2), "net": round(now - bought - interest, 2),
            "return_pct": round((now - bought - interest) / own * 100, 2),
            "own_share": round(equity / now * 100, 1), "call_price": round(call_price, 2),
            "status": "Margin call" if equity / now < MAINTENANCE else "Watch" if equity / now < MAINTENANCE + 0.05 else "Safe"}


def view(market, day, start):
    """Three fixed sample holdings, valued on the current sample day."""
    rows = []
    for name, ago, qty, lev in [("Aster Bank", 40, 120, 3), ("Medora Labs", 25, 60, 2), ("Sunfield Power", 12, 90, 2.5)]:
        opened, c = start - ago, market["stocks"][name]["candles"]
        days = (date.fromisoformat(market["days"][day]) - date.fromisoformat(market["days"][opened])).days
        rows.append({"name": name, "qty": qty, "leverage": lev, "days": days, "entry": c[opened]["close"], "price": c[day]["close"],
                     **position(c[opened]["close"], c[day]["close"], qty, lev, days)})
    return {"rows": rows, "rate": INTEREST, "maintenance": MAINTENANCE * 100,
            **{k: round(sum(r[k] for r in rows), 2) for k in ("value", "own", "loan", "interest", "net")}}
