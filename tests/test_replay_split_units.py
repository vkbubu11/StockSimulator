import json
import unittest
from unittest.mock import MagicMock

import pandas as pd
from portfolio.engine import simulate
from replay.session import export, offer
from strategy.config import StrategyConfig

DAYS = pd.bdate_range("2020-02-24", periods=5)
CFG = StrategyConfig(horizon_unit="trading_days", horizon=4, target_basis="gross")


class ReplayUnits(unittest.TestCase):
    def setUp(self):
        # Yahoo adjusted prices. A 3:2 split at DAYS[3]; original entry 52.125.
        self.bars = pd.DataFrame(dict(Open=34.75, High=35., Low=34., Close=34.75),
                                 index=DAYS, dtype="float32")
        self.factors = pd.DataFrame({"AAA": [1.5, 1.5, 1.5, 1., 1.]}, index=DAYS)

    def test_float32_and_split(self):
        book = simulate({DAYS[0]: ["AAA"]}, {"AAA": self.bars}, DAYS, DAYS[-1], 5000., CFG)
        adjusted = json.loads(export(book, CFG, "test", DAYS))
        actual = json.loads(export(book, CFG, "test", DAYS, self.factors))
        self.assertEqual(actual["price_basis"], "split_units")
        day1, day3 = actual["days"][1], actual["days"][3]
        event = day1["events"][0]
        self.assertAlmostEqual(event[3], 52.125)
        self.assertAlmostEqual(event[2], 2000. / 52.125)
        self.assertAlmostEqual(day3["holdings"][0][1], event[2] * 1.5)
        self.assertAlmostEqual(day3["holdings"][0][2], 34.75)
        self.assertAlmostEqual(actual["days"][-1]["events"][0][2], 2000. / 34.75)
        for a, b in zip(adjusted["days"], actual["days"]):
            self.assertEqual((a["cash"], a["equity"]), (b["cash"], b["equity"]))
            self.assertAlmostEqual(b["cash"] + sum(q*p for _, q, p, _ in b["holdings"]), b["equity"])
            for x, y in zip(a["events"], b["events"]):
                self.assertAlmostEqual(x[2]*x[3], y[2]*y[3])
                self.assertEqual(x[4:], y[4:])

    def test_offer_saves_float32(self):
        st = MagicMock()
        st.session_state = {}
        raw = {f: pd.DataFrame({"AAA": self.bars[f]}) for f in self.bars}
        offer(st, raw, DAYS[0], ["AAA"], CFG, .1, 4, 2000, 1, pd.offsets.BDay(), factors=self.factors)
        saved = json.loads(next(iter(st.session_state["portfolio_runs"].values())))
        self.assertAlmostEqual(saved["days"][1]["events"][0][3], 52.125)
        st.error.assert_not_called()

    def test_missing_factor_rejected(self):
        book = simulate({DAYS[0]: ["AAA"]}, {"AAA": self.bars}, DAYS, DAYS[-1], 5000., CFG)
        with self.assertRaisesRegex(ValueError, "Hiányzó részvényfelosztási"):
            export(book, CFG, "test", DAYS, self.factors.drop(DAYS[1]))
        for bad in (0., float("nan")):
            f = self.factors.copy()
            f.at[DAYS[1], "AAA"] = bad
            with self.assertRaisesRegex(ValueError, "Érvénytelen részvényfelosztási"):
                export(book, CFG, "test", DAYS, f)

    def test_stale_price_across_split(self):
        book = simulate({DAYS[0]: ["AAA"]}, {"AAA": self.bars.drop(DAYS[3])}, DAYS, DAYS[-1], 5000., CFG)
        data = json.loads(export(book, CFG, "test", DAYS, self.factors))
        holding = data["days"][3]["holdings"][0]
        self.assertTrue(holding[3])
        self.assertAlmostEqual(holding[1] * holding[2], 2000.)

if __name__ == "__main__":
    unittest.main()
