import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from strategy.selection import select_snapshot
from validation.holdout import FROZEN
from validation.metrics import one_at_a_time

sys.path.insert(0, str(Path(__file__).parents[1] / "research"))
from final_rule import adopt, kept_vs_all, lost_days, trades  # noqa: E402
from model_compare import pick  # noqa: E402


class FinalRule(unittest.TestCase):
    def test_daily_run_and_backtest_choose_the_same_company(self):
        snap = pd.DataFrame(dict(ticker=["ZZ", "AB", "CD", "EF"], fund=[.9, .9, .95, .6], price=5., dv20=2e6, rv63=1., ret3y=[-.1, -.2, .1, -.3], mc=3e9))
        live, _ = select_snapshot(snap, 30., set(), FROZEN)
        rule = (snap["fund"] >= FROZEN.min_fund_rank) & (snap["mc"] >= FROZEN.min_market_cap) & (snap["ret3y"] <= 0)
        cases = snap[rule].assign(day=pd.Timestamp("2020-03-16"), rank=snap["fund"])
        self.assertEqual(live["ticker"].iloc[0], "AB")  # CD is above its price of 3 years ago, AB wins the tie with ZZ by ticker
        self.assertEqual(pick(cases, cases["rank"])["ticker"].iloc[0], "AB")
        self.assertEqual(one_at_a_time(cases.assign(failed=False, exit_day=pd.Timestamp("2020-04-01")))["ticker"].iloc[0], "AB")

    def test_kept_vs_all_and_lost_days(self):
        day = pd.to_datetime(["2020-03-02", "2020-03-02", "2022-05-02", "2022-05-02"])
        d = pd.DataFrame({"day": day, "known": [True, True, True, False], "status": ["target", "expired", "target", "target"], "rule": [True, True, True, False]})
        excluded = pd.Series([False, True, False, False])
        v, lo, hi = kept_vs_all(d, excluded)
        self.assertAlmostEqual(v, 1 / 3 - 2 / 4)  # the unknown outcome counts as a failure
        self.assertLessEqual(lo, hi)
        self.assertAlmostEqual(lost_days(d, excluded), 0)
        self.assertAlmostEqual(lost_days(d, pd.Series([True, True, False, False])), .5)

    def test_too_little_kept_data_gives_no_bound_and_no_adoption(self):
        d = pd.DataFrame({"day": pd.to_datetime(["2020-01-01", "2021-01-01"]), "known": True, "status": ["expired", "target"], "rule": True})
        v, lo, hi = kept_vs_all(d, pd.Series([True, False]))
        self.assertTrue(np.isnan(lo) and np.isnan(hi))
        self.assertFalse(adopt(v, hi, 0., 0))
        v, lo, hi = kept_vs_all(d, pd.Series([True, True]))  # a rule that excludes everyone
        self.assertTrue(np.isnan(v))
        self.assertFalse(adopt(v, hi, 0., 0))
        self.assertTrue(trades(d.iloc[:0], None).empty)

    def test_adoption_needs_every_condition(self):
        self.assertTrue(adopt(-.02, -.001, .1, 0))
        for args in ((-.02, .001, .1, 0), (.01, -.001, .1, 0), (-.02, -.001, .25, 0), (-.02, -.001, .1, 1)):
            self.assertFalse(adopt(*args), args)


if __name__ == "__main__":
    unittest.main()
