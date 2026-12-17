import unittest

import numpy as np
import pandas as pd

from risk.ranking import choose_threshold, group_rate, logistic
from validation.calibration import day_picks, judge, platt, reliability


def cases(n=600, seed=0):
    r = np.random.default_rng(seed)
    d = pd.DataFrame({"day": pd.Timestamp("2016-01-04") + pd.to_timedelta(r.integers(0, 400, n), unit="D"), "ticker": [f"T{i}" for i in range(n)],
                      "strong": r.random(n) < .5, "ret3y": r.normal(0, 1, n), "rank": r.random(n), "mc": 1e10, "vol63": .9, "vix": 30., "known": True})
    good = np.where(d["strong"] & (d["ret3y"] <= 0), .98, np.where(d["strong"], .9, .7))
    return d.assign(failed=r.random(n) > good, net=.1, held_drop=-.1, exit_day=d["day"] + pd.Timedelta(days=20))


class Calibration(unittest.TestCase):
    def test_platt_recovers_frequency(self):
        r = np.random.default_rng(0)
        s = r.uniform(.5, .95, 5000)
        f = platt(s, r.random(5000) < s ** 2)
        np.testing.assert_allclose(f([.6, .9]), [.36, .81], atol=.04)

    def test_platt_never_turns_a_score_upside_down(self):
        s = np.r_[np.full(50, .9), np.full(50, .6)]
        f = platt(s, np.r_[np.zeros(50), np.ones(50)])
        self.assertEqual(f([.6, .9]).tolist(), [.5, .5])
        self.assertAlmostEqual(platt([.9] * 8, [1] * 8)([.1])[0], .9)  # only successes: smoothed frequency, not 1

    def test_reliability(self):
        t = reliability([.82, .84, .96], [1, 0, 1])
        self.assertEqual(t["n"].tolist(), [2, 1])
        self.assertEqual(t["actual"].tolist(), [.5, 1])


class Choice(unittest.TestCase):
    def test_day_picks(self):
        d = pd.DataFrame({"day": pd.to_datetime(["2022-01-03"] * 3 + ["2022-01-04"]), "ticker": list("CABD"), "rank": [.8, .9, .9, .9], "known": True})
        self.assertEqual(day_picks(d, [.95, .95, .95, .7], .9)["ticker"].tolist(), ["A"])  # ties: rank, then ticker; second day is skipped
        self.assertTrue(day_picks(d, [.5] * 4, .9).empty)  # an empty list is a valid answer
        self.assertTrue(day_picks(d, [np.nan] * 4, .0).empty)

    def test_unknown_outcome_is_counted_not_judged(self):
        d = cases(4).assign(day=pd.to_datetime(["2022-01-03", "2022-01-04", "2022-01-05", "2022-01-06"]), failed=[False, True, False, False], known=[True, True, True, False])
        days = pd.bdate_range("2022-01-03", periods=8)
        r = judge(day_picks(d, [.9] * 4, .5), days)
        self.assertEqual((r["coverage"], r["unknown"], r["days"]), (.5, 1, 3))
        self.assertAlmostEqual(r["hit"], 2 / 3)
        two = judge(day_picks(d.iloc[2:], [.9] * 2, .5), days[2:4])  # one known, one unknown
        self.assertEqual((two["coverage"], two["unknown"], two["days"]), (1, 1, 1))
        with self.assertRaises(ValueError):
            judge(day_picks(d, [.9] * 4, .5), days[:2])

    def test_threshold_needs_evidence(self):
        d = cases(30).assign(day=pd.bdate_range("2022-01-03", periods=30), failed=False)
        p = pd.Series(.92, d.index)
        self.assertEqual(choose_threshold(d, p), .8)
        self.assertIsNone(choose_threshold(d.iloc[:19], p[:19]))  # too few days: buy nothing
        self.assertIsNone(choose_threshold(d.assign(failed=[True] * 5 + [False] * 25), p))

    def test_no_permission_means_no_purchase_even_at_certainty(self):
        one = cases(1).assign(failed=False)
        p = group_rate(one, one)
        self.assertLess(p[0], 1)
        self.assertTrue(day_picks(one, [1.], choose_threshold(one, p)).empty)
        self.assertEqual(judge(day_picks(one, [1.], None), pd.DatetimeIndex(one["day"])), {"coverage": 0, "unknown": 0})

    def test_unknown_best_is_not_replaced_by_the_second(self):
        days = pd.bdate_range("2022-01-03", periods=25).repeat(2)
        d = cases(50).assign(day=days, ticker=["A", "B"] * 25, failed=[False, True] * 25, known=[False, True] * 25)
        p = pd.Series([.99, .9] * 25, d.index)
        self.assertIsNone(choose_threshold(d, p))  # 25 unknown picks are no evidence
        self.assertEqual(set(day_picks(d, p, .8)["ticker"]), {"A"})
        good = d.assign(failed=False, known=[i % 10 != 0 for i in range(50)])
        self.assertEqual(choose_threshold(good, p), .8)


class Ranking(unittest.TestCase):
    def test_group_rate_orders_groups_and_shrinks(self):
        past, new = cases(), pd.DataFrame({"strong": [False, True, True], "ret3y": [0., 1., -1.]})
        p = group_rate(past, new)
        self.assertTrue(p[0] < p[1] < p[2] < 1)
        few = group_rate(past[~past["strong"]], new)  # no experience with strong companies: the wide frequency
        np.testing.assert_allclose(few, few[0], atol=.005)

    def test_logistic_learns_from_its_own_blocks_only(self):
        a, b, new = cases(seed=1), cases(seed=2), cases(50, seed=3)
        p = logistic(a, b, new)
        self.assertTrue(((p > 0) & (p < 1)).all())
        np.testing.assert_allclose(p, logistic(a, b, new.assign(failed=~new["failed"])))  # its outcome is not an input
        g = new["strong"] & (new["ret3y"] <= 0)
        self.assertGreater(p[g].mean(), p[~new["strong"]].mean())


if __name__ == "__main__":
    unittest.main()
