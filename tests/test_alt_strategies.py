import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "research"))
from alt_strategies import best, equity, investable, run, summary  # noqa: E402
from validation.holdout import FROZEN  # noqa: E402


def bars(high_on_day_3, n=200):
    days = pd.bdate_range("2020-01-01", periods=n)
    close = pd.Series(10., days)
    high = close.copy()
    high.iloc[3] = high_on_day_3
    return pd.DataFrame({("Open", "A"): close, ("High", "A"): high, ("Low", "A"): close, ("Close", "A"): close}), days


class AltStrategies(unittest.TestCase):
    def test_best_picks_one_company_ties_by_ticker(self):
        score = pd.Series({"B": .5, "A": .5, "C": -.3, "D": np.nan})
        ok = pd.Series({"A": True, "B": True, "C": True, "D": True})
        self.assertEqual(best(score, ok, False)[0], "A")
        self.assertEqual(best(score, ok, True)[0], "C")
        self.assertIsNone(best(score, ok & False, False))

    def test_investable_pays_the_buying_fee_from_the_cash(self):
        self.assertAlmostEqual(investable(1000.), 993.)  # under the minimum fee
        self.assertAlmostEqual(investable(4000.), 4000. / 1.0045)
        self.assertIsNone(investable(7.))

    def test_target_follows_the_money_under_the_minimum_fee(self):
        prices, days = bars(11.13)  # above the 2000 USD fill price (x1.109945 + 0.25%), below the 1000 USD one (x1.114804 + 0.25%)
        choose = lambda day: ("A", 1.) if day == days[0] else None
        big = run(choose, prices, days, cash=2000., start=days[0], last=days[0])
        small = run(choose, prices, days, cash=1000., start=days[0], last=days[0])
        self.assertEqual((bool(big["failed"][0]), bool(small["failed"][0])), (False, True))
        self.assertAlmostEqual(small["amount"][0], 993.)
        self.assertAlmostEqual(big["cash_after"][0], 2000. * 1.1, places=6)  # the net target is exact for the money invested
        self.assertTrue(run(choose, prices, days, cash=6., start=days[0], last=days[0]).empty)  # no trade when the fee is not covered

    def test_equity_marks_the_drop_and_ends_at_the_exit_cash(self):
        days = pd.bdate_range("2020-01-01", periods=10)
        prices = pd.DataFrame({("Open", "A"): 10., ("Close", "A"): [10, 9, 8, 11, 11, 11, 11, 11, 11, 11]}, index=days)
        trades = pd.DataFrame({"ticker": ["A"], "day": [days[0]], "exit_day": [days[3]], "net": [.1], "known": [True], "failed": [False],
                               "amount": [investable(2000.)], "cash_before": [2000.], "cash_after": [2200.]})
        eq, busy = equity(trades, prices, days)
        self.assertAlmostEqual(eq.iloc[-1], 2200.)
        self.assertLess(eq.iloc[2], eq.iloc[1])
        self.assertEqual(int(busy.sum()), 3)
        r = summary("x", trades, eq, busy)
        self.assertAlmostEqual(r["total"], .1)
        self.assertLess(r["mdd"], 0)
        self.assertEqual((r["trades"], r["failed"]), (1, 0))

    def test_unknown_outcome_counts_as_failure(self):
        trades = pd.DataFrame({"known": [False], "failed": [True]})
        eq = pd.Series([2000., 1000.], pd.bdate_range("2020-01-01", periods=2))
        self.assertEqual(summary("x", trades, eq, pd.Series(True, eq.index))["failed"], 1)


if __name__ == "__main__":
    unittest.main()
