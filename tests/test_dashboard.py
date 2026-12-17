from dataclasses import replace
import unittest

import pandas as pd

from sim import TRADING_DAY
from strategy.config import StrategyConfig
from strategy.dashboard import last_close, sample, selection_key


class DashboardTests(unittest.TestCase):
    def test_exchange_close(self):
        for stamp, expected in [("2026-01-05 20:59", "2026-01-02"),
                                ("2026-01-05 21:00", "2026-01-05"),
                                ("2026-07-05 21:00", "2026-07-02")]:
            self.assertEqual(last_close(pd.Timestamp(stamp, tz="UTC"), TRADING_DAY), pd.Timestamp(expected))

    def test_change_filter_and_fee(self):
        days = pd.bdate_range("2025-01-06", periods=5)
        close = pd.DataFrame({"SPY": 100., "^VIX": [25., 25., 10., 10., 25.],
                              "A": 10., "B": 10.}, index=days)
        high = close.assign(A=12.)
        raw = pd.concat(dict(Open=close, High=high, Low=close, Close=close), axis=1)
        hist = raw, close.assign(A=.8, B=1.), close * 1e6, close * 0 + 1
        scores = pd.DataFrame(dict(date=days[0], ticker=["A", "B"], rank=[.9, .8], mc=3e9))
        cfg = StrategyConfig(horizon=2, horizon_unit="trading_days", target_basis="gross",
                             ranking="fund_then_ticker", require_not_above_3y=False)
        def run(**kw):
            return sample(hist, scores, set(), replace(cfg, **kw))
        self.assertEqual(selection_key(cfg), selection_key(replace(cfg, amount=500., horizon=5, target_gain=.05)))
        self.assertNotEqual(selection_key(cfg), selection_key(replace(cfg, min_price=30.)))
        self.assertEqual(run()["trades"], 2)
        self.assertEqual((run()["cases"], run()["rate"]), (2, 0.))
        self.assertGreater(run()["net"], run(amount=100.)["net"])
        self.assertEqual(run(min_volatility=.9)["rate"], 1.)
        self.assertEqual(run(min_price=11.)["cases"], 0)
        self.assertIsNone(run(ranking="probability"))
        raw.loc[days[1], ("High", "A")] = float("nan")
        self.assertEqual(run()["unknown"], 1)
        self.assertNotIn("trades", run())
