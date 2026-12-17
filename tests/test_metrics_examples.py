"""Reference calculation for docs/metrics.md, checked on its hand-worked examples. Offline."""
import json
from pathlib import Path
import unittest

import pandas as pd

EX = json.loads((Path(__file__).parent / "fixtures" / "metrics_examples.json").read_text(encoding="utf-8"))
RATE, MIN_FEE, TOL, LOSSES = 0.0045, 7.0, 0.0025, (0.10, 0.15, 0.20)


def fee(x):
    return max(RATE * x, MIN_FEE)


def net_return(gross, amount):
    v, paid = amount * (1 + gross), amount + fee(amount)
    return (v - fee(v) - paid) / paid


def gross_for_net(net, amount):
    need = (1 + net) * (amount + fee(amount))  # cash wanted after the selling fee
    return max(need / (1 - RATE), need + MIN_FEE) / amount - 1


def deadline(entry, market):
    return market[market <= entry + pd.DateOffset(months=6)][-1]


def evaluate(bars, market_end, last_day, net=0.10, amount=2000.0):
    """bars: [date, open, high, low, close], the first one is the entry day."""
    b = pd.DataFrame(bars, columns=["d", "o", "h", "l", "c"]).assign(d=lambda x: pd.to_datetime(x["d"]))
    price, end, last = b["o"][0], pd.Timestamp(market_end), pd.Timestamp(last_day)
    fill = price * (1 + gross_for_net(net, amount)) * (1 + TOL)
    w = b[b["d"] <= last]
    hit = w.index[w["h"] >= fill]
    raw = "target" if len(hit) else "open" if end < last else "delisted" if w["d"].iloc[-1] < last else "expired"
    held = w.loc[:hit[0]] if len(hit) else w
    first = []
    for x in LOSSES:
        level = price * (1 - x)
        lost = w.index[w["l"] <= level + 1e-9]
        if not len(hit) and not len(lost):
            first.append("neither")
        elif not len(lost) or (len(hit) and hit[0] < lost[0]):
            first.append("target_first")
        elif not len(hit) or lost[0] < hit[0]:
            first.append("loss_first")
        else:  # both on one day: only the open can tell the order
            o = w["o"][hit[0]]
            first.append("target_first" if o >= fill else "loss_first" if o <= level else "ambiguous")
    return {"raw": raw, "mature": end >= last, "first": first, "drop": round(held["l"].min() / price - 1, 3)}


class MetricsExamples(unittest.TestCase):
    def test_examples(self):
        for e in EX:
            with self.subTest(e["name"]):
                self.assertEqual(evaluate(e["bars"], e["market_end"], e["last_day"]), e["expected"])

    def test_denominator_is_mature_cases(self):
        r = [evaluate(e["bars"], e["market_end"], e["last_day"]) for e in EX]
        mature = [x for x in r if x["mature"]]
        self.assertEqual((sum(x["raw"] == "target" for x in mature), len(mature)), (6, 9))

    def test_net_and_gross(self):
        self.assertAlmostEqual(net_return(0.10, 2000), 0.0901, 4)
        self.assertAlmostEqual(gross_for_net(0.10, 2000), 0.1099, 4)
        self.assertAlmostEqual(gross_for_net(0.10, 500), 0.1294, 4)
        for a in (100, 500, 1555.5, 2000, 10000):
            self.assertAlmostEqual(net_return(gross_for_net(0.10, a), a), 0.10, 12)

    def test_calendar_deadline(self):
        market = pd.bdate_range("2025-01-01", "2026-12-31")
        self.assertEqual(deadline(pd.Timestamp("2025-08-29"), market), pd.Timestamp("2026-02-27"))  # 28 Feb is a Saturday
        self.assertEqual(deadline(pd.Timestamp("2026-01-02"), market), pd.Timestamp("2026-07-02"))


if __name__ == "__main__":
    unittest.main()
