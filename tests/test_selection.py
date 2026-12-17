import unittest
from dataclasses import replace

import pandas as pd

from strategy.config import StrategyConfig
from strategy.selection import select_snapshot, three_year_return


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.cfg = StrategyConfig(ranking="fund_then_ticker", top_n=2)
        self.data = pd.DataFrame(dict(ticker=list("DABC"), fund=[.8, .8, .9, .95],
                                      p=[.99, .89, .8, .7], price=1., dv20=1e6,
                                      rv63=.8, ret3y=0., mc=2e9))

    def select(self, frame, vix=24.5):
        return select_snapshot(frame, vix, {"C"}, self.cfg)

    def test_snapshot_order_and_exclusions(self):
        live, excluded = self.select(self.data)
        historical, other = self.select(self.data.iloc[::-1].drop(columns="p"))
        self.assertEqual(live.ticker.tolist(), ["B", "A"])
        self.assertEqual(live.ticker.tolist(), historical.ticker.tolist())
        self.assertEqual(excluded.to_dict(), {"C": "spac", "D": "outside_top"})
        pd.testing.assert_series_equal(excluded, other)

    def test_missing_inputs(self):
        for col in ("price", "dv20", "rv63", "fund", "mc", "ret3y"):
            with self.subTest(col):
                self.assertTrue(self.select(self.data.drop(columns=col))[0].empty)
        self.assertTrue(select_snapshot(self.data, 25, None, self.cfg)[0].empty)

    def test_no_signal(self):
        for vix, reason in [(24, "no_signal"), (None, "missing_vix")]:
            picks, reasons = self.select(self.data, vix)
            self.assertTrue(picks.empty)
            self.assertEqual(reasons.tolist(), [reason] * 4)

    def test_probability_mode(self):
        cfg = replace(self.cfg, ranking="probability")
        self.assertEqual(select_snapshot(self.data, 25, set(), cfg)[0].ticker.tolist(), ["D", "A"])
        self.assertTrue(select_snapshot(self.data.drop(columns="p"), 25, set(), cfg)[0].empty)

    def test_lag(self):
        frame = pd.DataFrame({"A": [50.] + [100.] * 755 + [45.]})
        self.assertTrue(three_year_return(frame.iloc[1:]).isna().all())
        self.assertAlmostEqual(three_year_return(frame)["A"], -.1)
