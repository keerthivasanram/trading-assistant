"""Mutual funds: monthly SIP tracking and money-weighted return (XIRR)."""
from datetime import date


def xirr(flows):
    """Yearly return that makes dated cash flows balance. Bisection: slower than Newton, never diverges."""
    start = flows[0][0]

    def present(rate):
        return sum(a / (1 + rate) ** ((d - start).days / 365) for d, a in flows)
    low, high = -0.99, 10.0
    if present(low) * present(high) > 0:
        return None
    for _ in range(80):
        mid = (low + high) / 2
        if present(low) * present(mid) <= 0:
            high = mid
        else:
            low = mid
    return round(mid * 100, 2)


def view(market, day):
    rows, history = [], {}
    for (name, f), sip in zip(market["funds"].items(), (6000, 4000, 2000)):
        units = invested = 0.0
        flows, month = [], None
        for i in range(day + 1):
            d = market["days"][i]
            if d[:7] != month:                       # SIP on the first trading day of each month
                month = d[:7]
                units += sip / f["nav"][i]
                invested += sip
                flows.append((date.fromisoformat(d), -sip))
            h = history.setdefault(d, [0.0, 0.0])
            h[0] += units * f["nav"][i]
            h[1] += invested
        value = units * f["nav"][day]
        rows.append({"name": name, "kind": f["kind"], "sip": sip, "nav": f["nav"][day], "units": round(units, 3),
                     "invested": invested, "value": round(value, 2), "gain": round(value - invested, 2),
                     "xirr": xirr(flows + [(date.fromisoformat(market["days"][day]), value)]), "instalments": len(flows)})
    total = sum(r["value"] for r in rows)
    for r in rows:
        r["share"] = round(r["value"] / total * 100, 1)
    return {"rows": rows, "value": round(total, 2), "invested": sum(r["invested"] for r in rows),
            "history": [{"time": d, "value": round(v, 2), "invested": i} for d, (v, i) in history.items()]}
