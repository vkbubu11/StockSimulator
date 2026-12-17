import unittest

import numpy as np
import pandas as pd

from validation.metrics import failure_summary, one_at_a_time, rate_difference, without_year
from validation.splits import HOLDOUT_START, episodes, walk_forward


class Splits(unittest.TestCase):
    def setUp(self):
        self.days = pd.bdate_range("2015-01-01", "2022-12-30")
        self.end = self.days + pd.DateOffset(months=6)

    def test_no_outcome_reaches_a_later_block(self):
        seen = []
        for year, train, cal, test in walk_forward(self.days, self.end, 2019):
            seen.append(year)
            self.assertTrue(train.any() and cal.any())
            self.assertFalse((train & cal).any() or (train & test).any() or (cal & test).any())
            self.assertLess(self.end[train].max(), self.days[cal].min())
            self.assertLess(self.end[cal].max(), self.days[test].min())
            self.assertTrue((self.days[test].year == year).all())
        self.assertEqual(seen, [2019, 2020, 2021, 2022])

    def test_boundary_is_exact(self):
        days = pd.DatetimeIndex(["2014-06-29", "2014-07-01", "2016-06-29", "2016-07-01", "2017-03-01"])
        _, train, cal, test = next(walk_forward(days, days + pd.DateOffset(months=6), 2017))
        self.assertEqual(train.tolist(), [True, False, False, False, False])  # 1 July ends on 1 January, the first day of the next block
        self.assertEqual(cal.tolist(), [False, False, True, False, False])
        self.assertEqual(test.tolist(), [False, False, False, False, True])

    def test_refuses_holdout_and_missing_deadline(self):
        d = pd.DatetimeIndex([HOLDOUT_START])
        with self.assertRaises(ValueError):
            next(walk_forward(d, d + pd.DateOffset(months=6), 2026))
        with self.assertRaises(ValueError):
            next(walk_forward(self.days[:1], pd.DatetimeIndex([pd.NaT]), 2015))

    def test_window_reaching_holdout_is_left_out(self):
        days = pd.DatetimeIndex(["2026-06-16", "2026-06-17", "2026-12-17"])
        end = pd.DatetimeIndex(["2026-12-17", "2026-12-18", "2027-06-18"])  # the second one ends exactly on the first holdout day
        _, _, _, test = next(walk_forward(days, end, 2026))
        self.assertEqual(test.tolist(), [True, False, False])
        self.assertEqual(list(walk_forward(days[1:], end[1:], 2026)), [])

    def test_episodes(self):
        d = pd.to_datetime(["2020-03-20", "2020-03-02", "2020-04-19", "2020-05-20", "2020-03-02"])  # gaps 18, 30, 31 days
        self.assertEqual(episodes(d).tolist(), [1, 1, 1, 2, 1])


class Metrics(unittest.TestCase):
    def cases(self, failed):
        days = pd.date_range("2016-01-04", periods=len(failed), freq="100D")
        return pd.DataFrame({"day": days.repeat(10), "ticker": [f"T{i}" for i in range(10)] * len(failed), "failed": np.repeat(failed, 10)})

    def test_interval_uses_episodes_not_cases(self):
        r = failure_summary(self.cases([True] + [False] * 9))
        self.assertEqual((r["cases"], r["episodes"], r["failed_episodes"]), (100, 10, 1))
        self.assertAlmostEqual(r["rate"], .1)
        self.assertEqual(r["ci"][0], 0)
        self.assertGreaterEqual(r["ci"][1], .3)  # 100 independent cases would give about 0.17

    def test_zero_failures_still_have_an_upper_bound(self):
        r = failure_summary(self.cases([False] * 9))
        self.assertEqual(r["ci"], [0, 0])
        self.assertAlmostEqual(r["upper_episode"], 1 - .05 ** (1 / 9), 6)

    def test_difference_pairs_episodes(self):
        c = self.cases([True, False, True, False, False, True])
        group = c["ticker"] == "T0"
        c.loc[group, "failed"] = False
        d, ci = rate_difference(c, group)
        self.assertAlmostEqual(d, -.5)
        self.assertLess(ci[0], -.5)
        self.assertLessEqual(ci[1], 0)

    def test_without_2020(self):
        c = self.cases([False] * 30)
        self.assertNotIn(2020, set(without_year(c)["day"].dt.year))
        self.assertIn(2020, set(c["day"].dt.year))

    def test_one_at_a_time(self):
        d = pd.to_datetime(["2022-01-03", "2022-01-03", "2022-01-05", "2022-01-10"])
        c = pd.DataFrame({"day": d, "ticker": list("ABCD"), "rank": [.7, .9, 1, .8], "failed": [True, False, True, False],
                          "exit_day": pd.to_datetime(["2022-02-01", "2022-01-10", "2022-01-06", "2022-01-12"])})
        self.assertEqual(one_at_a_time(c)["ticker"].tolist(), ["B", "D"])
        c["rank"] = .9
        for order in (c, c.iloc[::-1]):  # a tie is decided by ticker, not by input order
            self.assertEqual(one_at_a_time(order)["ticker"].tolist(), ["A"])


if __name__ == "__main__":
    unittest.main()
