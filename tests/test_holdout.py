import unittest

import numpy as np
import pandas as pd

from validation.holdout import FROZEN, FROZEN_ID, candidates, lower_bound, missing_bankruptcies, outcomes, verdict

DAYS = pd.bdate_range("2019-01-01", periods=1100)


def market(**closes):
    """Jumpy prices (high volatility); every company trades plenty."""
    wiggle = np.where(np.arange(len(DAYS)) % 2, 1.06, 1.)
    f = {}
    for t, level in closes.items():
        c = level * wiggle
        for k, v in (("Open", c), ("High", c * 1.005), ("Low", c * .995), ("Close", c), ("Volume", np.full(len(c), 1e6)), ("Traded", c)):
            f[k, t] = v
    return pd.DataFrame(f, DAYS)


class Frozen(unittest.TestCase):
    def test_rule_is_frozen(self):
        self.assertEqual(FROZEN.strategy_id, FROZEN_ID)
        self.assertEqual((FROZEN.min_vix, FROZEN.min_volatility, FROZEN.min_fund_rank, FROZEN.min_market_cap, FROZEN.require_not_above_3y, FROZEN.target_basis, FROZEN.target_gain, FROZEN.horizon),
                         (24.5, .8, .7, 2e9, True, "net", .1, 6))


class Pipeline(unittest.TestCase):
    def setUp(self):
        flat, n = np.full(len(DAYS), 50.), len(DAYS)
        up = np.where(np.arange(n) < 500, 25., 50.)  # dearer than three years ago
        later = flat.copy()
        later[810:] = 60.  # reaches the target after the decision
        self.prices = market(FLAT=flat, UP=up, WIN=later, WEAK=flat, SPAC=flat)
        self.scores = pd.DataFrame([(t, d, r, 5e9) for d in DAYS[::21] for t, r in (("FLAT", .8), ("UP", .9), ("WIN", .95), ("WEAK", .5), ("SPAC", .9))], columns=["ticker", "date", "rank", "mc"])
        self.vix = pd.Series(15., DAYS)
        self.vix.iloc[[800, 801, 1090]] = 30.  # the last one has no finished window

    def test_candidates(self):
        c, days = candidates(self.prices, self.scores, self.vix, DAYS, spacs={"SPAC"})
        self.assertEqual(list(days), list(DAYS[[800, 801]]))
        self.assertEqual(c[c["day"] == DAYS[800]]["ticker"].tolist(), ["WIN", "UP", "FLAT"])  # strongest first
        self.assertEqual(c[c["filter"]]["ticker"].unique().tolist(), ["WIN", "FLAT"])
        only, _ = candidates(self.prices, self.scores, self.vix, DAYS, spacs={"SPAC"}, only={"UP"})
        self.assertEqual(only["ticker"].tolist(), ["UP", "UP"])

    def test_candidates_ignore_the_future(self):
        a, _ = candidates(self.prices, self.scores, self.vix, DAYS)
        p, s = self.prices.copy(), self.scores.copy()
        p.iloc[802:] *= 3
        s.loc[s["date"] > DAYS[801], "rank"] = 0
        pd.testing.assert_frame_equal(a, candidates(p, s, self.vix, DAYS)[0])

    def test_outcomes_and_delay(self):
        c, _ = candidates(self.prices, self.scores, self.vix, DAYS, spacs={"SPAC"})
        o = outcomes(c, self.prices, DAYS).set_index(["day", "ticker"])
        self.assertFalse(o.loc[(DAYS[800], "WIN"), "failed"])
        self.assertTrue(o.loc[(DAYS[800], "FLAT"), "failed"])
        self.assertTrue(o["known"].all())
        self.assertAlmostEqual(o.loc[(DAYS[800], "WIN"), "net"], .1)
        late = outcomes(c, self.prices, DAYS, delay=15).set_index(["day", "ticker"])
        self.assertTrue(late.loc[(DAYS[800], "WIN"), "failed"])  # bought after the rise


class Verdict(unittest.TestCase):
    def cases(self, fails, others, episodes=6, per=10):
        d = pd.date_range("2014-01-06", periods=episodes, freq="200D")
        one = lambda flag, f: pd.DataFrame({"day": d.repeat(per), "ticker": [f"{flag}{i}" for i in range(per)] * episodes, "rank": .8, "filter": flag, "known": True, "net": .1,
                                            "failed": [i < f for i in range(per)] * episodes, "exit_day": d.repeat(per) + pd.Timedelta(days=30)})
        return pd.concat([one(True, fails), one(False, others)], ignore_index=True)

    def test_filter_works(self):
        self.assertTrue(verdict(self.cases(0, 3))["filter_works"])
        self.assertFalse(verdict(self.cases(3, 3))["filter_works"])

    def test_goal_needs_enough_trades(self):
        v = verdict(self.cases(0, 3))
        self.assertEqual((v["hit"], v["trades"], v["trades_failed"]), (1, 6, 0))
        self.assertFalse(v["goal_met"])  # six perfect trades prove only about 61%
        self.assertTrue(verdict(self.cases(0, 3, episodes=29))["goal_met"])
        self.assertFalse(verdict(self.cases(0, 3, episodes=28))["goal_met"])

    def test_too_little_data(self):
        for c in (self.cases(0, 3, episodes=4), self.cases(0, 3, per=4)):
            self.assertIsNone(verdict(c)["filter_works"])
            self.assertIsNone(verdict(c)["goal_met"])
        self.assertIsNone(verdict(self.cases(0, 3).assign(known=False))["goal_met"])

    def test_bounds(self):
        self.assertAlmostEqual(lower_bound(29, 29), .05 ** (1 / 29))
        self.assertEqual(lower_bound(0, 5), 0)
        hit, net = missing_bankruptcies(pd.DataFrame({"failed": [False] * 10, "net": .1}))
        self.assertAlmostEqual(hit, .1)
        self.assertAlmostEqual(net, .1 / 1.1)


if __name__ == "__main__":
    unittest.main()
