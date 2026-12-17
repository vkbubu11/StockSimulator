from dataclasses import replace
import unittest

import pandas as pd

from portfolio.engine import simulate
from strategy.config import StrategyConfig


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.days = pd.bdate_range("2025-01-02", periods=12)
        self.cfg = StrategyConfig(horizon_unit="trading_days", horizon=2, max_positions=3)
        self.prices = {t: pd.DataFrame(dict(Open=100., High=101., Low=99., Close=100.),
                                       index=self.days) for t in "ABC"}

    def run_book(self, signals, cash=10000., **kwargs):
        return simulate({self.days[i]: names for i, names in signals.items()},
                        self.prices, self.days, self.days[9], cash, self.cfg, **kwargs)

    def test_simultaneous_orders_and_expiry(self):
        r = self.run_book({0: ["A", "B"], 1: ["B"], 2: ["B"]}, 2009)
        self.assertEqual(r["rejected"].reason.tolist(), ["cash"] * 3)
        self.assertEqual(r["orders"].action.tolist(), ["buy", "expired"])
        d = r["daily"]
        self.assertEqual(d.cash.min(), 0.)
        self.assertEqual(d.cash.iloc[-1], 1991.)
        self.assertEqual(d.invested.iloc[1], 2000.)
        self.assertEqual(r["total_fees"], 18.)
        self.assertAlmostEqual(r["max_drawdown"], 18 / 2009)
        self.assertAlmostEqual(r["mean_exposure"], 0.1)

    def test_no_reuse_until_next_session(self):
        self.prices["A"].loc[self.days[1], "High"] = 120
        r = self.run_book({0: ["A", "B"], 1: ["C"]}, 2009)
        self.assertEqual(r["orders"].ticker.tolist(), ["A", "A", "C", "C"])
        self.assertAlmostEqual(r["daily"].cash.iloc[1], 2009 * 1.1)
        self.assertAlmostEqual(r["total_return"], .1 - 18 / 2009)
        self.assertEqual(r["daily"].opening_capital.iloc[1], 2000.)

    def test_sector_and_capacity(self):
        self.cfg = replace(self.cfg, max_positions=2)
        r = self.run_book({0: ["A", "B", "C"], 1: ["A", "B"]},
                          sectors={"A": "x", "B": "x", "C": "y"}, sector_limit=1)
        self.assertEqual(r["rejected"].reason.tolist(), ["sector_limit", "held", "position_limit"])

    def test_correlation_uses_decision_data(self):
        for t in "AB":
            self.prices[t].loc[self.days[:4], "Close"] = [100, 99, 101, 100]
        self.prices["B"].loc[self.days[4], "Close"] = 99
        r = self.run_book({3: ["A", "B", "C"]}, max_correlation=.75, lookback=3)
        self.assertEqual(r["rejected"].reason.tolist(), ["correlation_limit", "unknown_correlation"])

    def test_expiry_gap_does_not_create_cash(self):
        self.prices["A"] = self.prices["A"].drop(self.days[2])
        r = self.run_book({0: ["A"], 2: ["B"]}, 2009)
        self.assertEqual(r["daily"].cash.iloc[-1], 0.)
        self.assertEqual(r["open_positions"], ("A",))
        self.assertEqual(r["stale_days"], 8)

    def test_no_trade_and_unknown_inputs(self):
        r = self.run_book({0: ["Z", "A"]}, sector_limit=1)
        self.assertEqual(r["rejected"].reason.tolist(), ["missing_entry", "unknown_sector"])
        self.assertEqual(r["total_return"], 0.)

    def test_equity_and_prefix(self):
        self.prices["A"].loc[self.days[1], ["Low", "Close"]] = [78, 80]
        r = self.run_book({0: ["A"], 1: ["B"]})
        self.assertEqual(r["daily"].equity.iloc[1], 9591)
        self.assertAlmostEqual(r["max_drawdown"], .0409)
        self.prices["A"].loc[self.days[2], "High"] = 120
        changed = self.run_book({0: ["A"], 1: ["B"]})
        pd.testing.assert_frame_equal(r["daily"].iloc[:2], changed["daily"].iloc[:2])
        self.assertAlmostEqual(changed["orders"].flow.sum() + 10000, changed["daily"].cash.iloc[-1])
