"""Market analysis: index trend, breadth, sector strength and the day's movers."""
from .delivery import average


def view(m, day):
    idx = m["index"]
    a50, a200 = (sum(idx[day - n + 1:day + 1]) / n for n in (50, 200))
    trend = "Rising" if idx[day] > a50 > a200 else "Falling" if idx[day] < a50 < a200 else "Mixed"
    moves, sectors, above = [], {}, 0
    for name, s in m["stocks"].items():
        c = s["candles"]
        moves.append({"name": name, "sector": s["sector"], "price": c[day]["close"],
                      "pct": round((c[day]["close"] / c[day - 1]["close"] - 1) * 100, 2)})
        sectors.setdefault(s["sector"], []).append((c[day]["close"] / c[day - 21]["close"] - 1) * 100)
        above += c[day]["close"] > average(c, day, 50)
    moves.sort(key=lambda r: -r["pct"])
    return {"level": idx[day], "change": round((idx[day] / idx[day - 1] - 1) * 100, 2), "trend": trend,
            "a50": round(a50, 2), "a200": round(a200, 2), "above": above, "total": len(moves),
            "up": sum(r["pct"] > 0 for r in moves), "down": sum(r["pct"] < 0 for r in moves), "movers": moves,
            "sectors": sorted(({"name": k, "pct": round(sum(v) / len(v), 2)} for k, v in sectors.items()), key=lambda r: -r["pct"]),
            "index": [{"time": m["days"][i], "value": idx[i]} for i in range(day + 1)]}
