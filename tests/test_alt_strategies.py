import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "research"))
from alt_strategies import best, equity, summary  # noqa: E402
from validation.holdout import FROZEN  # noqa: E402


class AltStrategies(unittest.TestCase):
    def test_best_picks_one_company_ties_by_ticker(self):
        score = pd.Series({"B": .5, "A": .5, "C": -.3, "D": np.nan})
        ok = pd.Series({"A": True, "B": True, "C": True, "D": True})
        self.assertEqual(best(score, ok, False)[0], "A")
        self.assertEqual(best(score, ok, True)[0], "C")
        self.assertIsNone(best(score, ok & False, False))

    def test_equity_compounds_the_exact_net_and_counts_the_days_held(self):
        days = pd.bdate_range("2020-01-01", periods=10)
        prices = pd.DataFrame({("Open", "A"): 10., ("Close", "A"): [10, 9, 8, 11, 11, 11, 11, 11, 11, 11]}, index=days)
        trades = pd.DataFrame({"ticker": ["A"], "day": [days[0]], "exit_day": [days[3]], "net": [.1], "known": [True], "failed": [False]})
        eq, busy = equity(trades, prices, days)
        self.assertAlmostEqual(eq.iloc[-1], FROZEN.amount * 1.1)
        self.assertLess(eq.iloc[2], eq.iloc[1])  # the drop while held is marked
        self.assertEqual(int(busy.sum()), 3)
        r = summary("x", trades, eq, busy)
        self.assertAlmostEqual(r["total"], .1)
        self.assertLess(r["mdd"], 0)
        self.assertEqual((r["trades"], r["failed"]), (1, 0))

    def test_unknown_outcome_counts_as_failure(self):
        days = pd.bdate_range("2020-01-01", periods=5)
        prices = pd.DataFrame({("Open", "A"): 10., ("Close", "A"): [10, 10, 5, 5, 5]}, index=days)
        trades = pd.DataFrame({"ticker": ["A"], "day": [days[0]], "exit_day": [days[4]], "net": [np.nan], "known": [False], "failed": [True]})
        eq, busy = equity(trades, prices, days)
        self.assertLess(eq.iloc[-1], FROZEN.amount * .5)  # marked at the last price, both fees paid
        self.assertEqual(summary("x", trades, eq, busy)["failed"], 1)


if __name__ == "__main__":
    unittest.main()
