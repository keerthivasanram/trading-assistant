import copy
import unittest
from datetime import date

from engine import data, funds, mtf
from engine.delivery import MAX_PER_SECTOR, MAX_POSITIONS, Delivery

M = data.build()


def run(market, last=400, paused=False):
    d = Delivery(market)
    d.paused = paused
    for day in range(200, last + 1):
        d.step(day)
        assert d.cash >= 0 and len(d.positions) <= MAX_POSITIONS
        sectors = [market["stocks"][n]["sector"] for n in d.positions]
        assert all(sectors.count(s) <= MAX_PER_SECTOR for s in sectors)
    return d


class EngineTests(unittest.TestCase):
    def test_limits_hold_and_trades_happen(self):
        self.assertGreater(len(run(M).trades), 5)

    def test_future_prices_do_not_change_past_orders(self):
        changed = copy.deepcopy(M)
        for s in changed["stocks"].values():
            for c in s["candles"][301:]:
                for k in ("open", "high", "low", "close"):
                    c[k] *= 3
        self.assertEqual(run(M, 300).orders, run(changed, 300).orders)

    def test_pause_blocks_buys(self):
        self.assertEqual(run(M, paused=True).orders, [])

    def test_cash_reconciles(self):
        d = run(M)
        flow = sum((-1 if o["side"] == "BUY" else 1) * o["qty"] * o["price"] - o["charges"] for o in d.orders)
        self.assertAlmostEqual(d.cash, d.capital + flow, places=2)

    def test_mtf_by_hand(self):
        r = mtf.position(100, 110, 100, 2, 365, 10)
        self.assertEqual((r["own"], r["loan"], r["interest"], r["net"]), (5000, 5000, 500, 500))
        edge = mtf.position(100, r["call_price"] - 0.1, 100, 2, 365, 10)
        self.assertEqual(edge["status"], "Margin call")

    def test_xirr_by_hand(self):
        self.assertAlmostEqual(funds.xirr([(date(2025, 1, 1), -100), (date(2026, 1, 1), 112)]), 12, places=1)


if __name__ == "__main__":
    unittest.main()
