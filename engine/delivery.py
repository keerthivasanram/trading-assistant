"""Delivery automation: scan -> signal -> risk check -> paper order -> exit.

The rule is the textbook 20/50-day moving-average crossover. A signal uses the day's close and
the order fills at the NEXT day's open, so the engine never uses a price it could not have known.
"""
FAST, SLOW, STOP = 20, 50, 0.10
MAX_POSITIONS, MAX_PER_SECTOR = 6, 2


def average(candles, day, n):
    return None if day < n - 1 else sum(c["close"] for c in candles[day - n + 1:day + 1]) / n


def charges(value, side):
    """Approximate Indian delivery charges: STT, exchange fee, GST on the fee, stamp duty on buys."""
    fee = value * 0.0000297
    return round(value * 0.001 + fee * 1.18 + (value * 0.00015 if side == "BUY" else 0), 2)


class Delivery:
    def __init__(self, market, capital=500000.0):
        self.m, self.capital, self.cash = market, capital, capital
        self.positions, self.pending, self.orders, self.trades, self.log, self.equity = {}, [], [], [], [], []
        self.paused = False

    def price(self, name, day, field="close"):
        return self.m["stocks"][name]["candles"][day][field]

    def value(self, day):
        return self.cash + sum(p["qty"] * self.price(n, day) for n, p in self.positions.items())

    def note(self, day, step, text):
        self.log.append({"date": self.m["days"][day], "step": step, "text": text})

    def risk_check(self, name, day):
        """Returns why a buy is blocked, or None when it may go ahead."""
        sector = self.m["stocks"][name]["sector"]
        waiting = [o["name"] for o in self.pending if o["side"] == "BUY"]
        held = list(self.positions) + waiting
        if self.paused:
            return "new buys are paused"
        if len(held) >= MAX_POSITIONS:
            return f"already at {MAX_POSITIONS} positions"
        if sum(self.m["stocks"][n]["sector"] == sector for n in held) >= MAX_PER_SECTOR:
            return f"already {MAX_PER_SECTOR} positions in {sector}"
        return None

    def fill(self, day):
        # Sells first, so their cash is available to the buys.
        for o in sorted(self.pending, key=lambda o: o["side"] == "BUY"):
            name, price = o["name"], self.price(o["name"], day, "open")
            if o["side"] == "BUY":
                if self.paused:
                    self.note(day, "Risk", f"{name}: order cancelled, new buys are paused")
                    continue
                budget = min(self.value(day - 1) / MAX_POSITIONS, self.cash * 0.995)
                qty = int(budget / price)
                if qty < 1:
                    self.note(day, "Risk", f"{name}: order cancelled, not enough cash")
                    continue
                cost = charges(qty * price, "BUY")
                self.cash -= qty * price + cost
                self.positions[name] = {"qty": qty, "entry": price, "date": self.m["days"][day], "peak": price, "cost": cost}
            else:
                p = self.positions.pop(name)
                qty, cost = p["qty"], charges(p["qty"] * price, "SELL")
                self.cash += qty * price - cost
                self.trades.append({"name": name, "bought": p["date"], "sold": self.m["days"][day], "qty": qty,
                                    "entry": p["entry"], "exit": price, "reason": o["reason"],
                                    "net": round((price - p["entry"]) * qty - p["cost"] - cost, 2)})
            self.orders.append({"date": self.m["days"][day], "name": name, "side": o["side"], "qty": qty,
                                "price": price, "charges": cost, "reason": o["reason"]})
            self.note(day, "Order", f"{o['side']} {qty} {name} at {price:,.2f} (paper)")
        self.pending = []

    def scan(self, day):
        exits = signals = 0
        for name, p in self.positions.items():
            candles, close = self.m["stocks"][name]["candles"], self.price(name, day)
            p["peak"] = max(p["peak"], close)
            reason = None
            if close <= p["peak"] * (1 - STOP):
                reason = "10% trailing stop"
            elif average(candles, day, FAST) < average(candles, day, SLOW):
                reason = "Trend ended"
            if reason:
                exits += 1
                self.pending.append({"name": name, "side": "SELL", "reason": reason})
                self.note(day, "Exit", f"{name}: {reason.lower()}, sell at next open")
        for name, s in self.m["stocks"].items():
            if name in self.positions or day < SLOW:
                continue
            c = s["candles"]
            if average(c, day, FAST) > average(c, day, SLOW) and average(c, day - 1, FAST) <= average(c, day - 1, SLOW):
                signals += 1
                blocked = self.risk_check(name, day)
                if blocked:
                    self.note(day, "Risk", f"{name}: signal skipped, {blocked}")
                else:
                    self.pending.append({"name": name, "side": "BUY", "reason": "20-day average crossed above 50-day"})
                    self.note(day, "Signal", f"{name}: crossover passed risk checks, buy at next open")
        self.note(day, "Scan", f"{len(self.m['stocks'])} shares checked, {signals} buy signals, {exits} exits")

    def step(self, day):
        self.fill(day)
        self.scan(day)
        self.equity.append({"time": self.m["days"][day], "value": round(self.value(day), 2)})

    def view(self, day):
        rows = []
        for n, p in self.positions.items():
            now = self.price(n, day)
            rows.append({"name": n, "sector": self.m["stocks"][n]["sector"], "qty": p["qty"], "entry": p["entry"], "price": now,
                         "stop": round(p["peak"] * (1 - STOP), 2), "pnl": round((now - p["entry"]) * p["qty"], 2),
                         "pct": round((now / p["entry"] - 1) * 100, 2)})
        wins = sum(t["net"] > 0 for t in self.trades)
        return {"value": round(self.value(day), 2), "cash": round(self.cash, 2), "capital": self.capital, "paused": self.paused,
                "positions": rows, "pending": self.pending, "orders": self.orders[::-1][:12], "trades": self.trades[::-1][:12],
                "trade_count": len(self.trades), "wins": wins, "log": self.log[::-1][:40], "equity": self.equity}
