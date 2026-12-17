import unittest

import numpy as np
import pandas as pd

from fundamental_study import panel
from research import holdout_run
from validation.holdout import FROZEN, FROZEN_ID, candidates, lower_bound, missing_bankruptcies, outcomes, verdict, worst_case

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


class Score(unittest.TestCase):
    def test_later_price_error_leaves_earlier_ranks_alone(self):
        r, q = np.random.default_rng(0), pd.date_range("2018-03-31", periods=18, freq="QE")
        f = []
        for k, t in enumerate(("X", "Y", "Z")):
            for item in ("rev", "gp", "ni", "cfo", "wshares"):
                f += [(item, e - pd.Timedelta(days=90), e, (k + 2) * 1e7 * (1 + r.random()), e + pd.Timedelta(days=40), t) for e in q]
            for item in ("assets", "liab", "equity", "cash", "shares"):
                f += [(item, pd.NaT, e, (k + 2) * 1e8 * (1 + r.random()), e + pd.Timedelta(days=40), t) for e in q]
        facts = pd.DataFrame(f, columns=["item", "start", "end", "val", "filed", "ticker"])
        p = market(X=np.full(len(DAYS), 50.), Y=np.full(len(DAYS), 40.), Z=np.full(len(DAYS), 30.), SPY=np.full(len(DAYS), 300.))
        p = pd.concat([p, p[["Close"]].rename(columns={"Close": "Adj Close"}, level=0), (p[["Close"]] * 0).rename(columns={"Close": "Stock Splits"}, level=0)], axis=1)
        jump = p.copy()
        for k in ("Open", "High", "Low", "Close", "Adj Close"):
            jump[k, "Y"] = np.where(DAYS >= DAYS[900], 20, 1) * p[k, "Y"]
        self.assertGreater(jump["Adj Close", "Y"].pct_change().max(), 9)
        before = lambda d: d[d["date"] < DAYS[900]].sort_values(["date", "ticker"])[["date", "ticker", "rank"]].reset_index(drop=True)
        clean, broken = panel(facts, p, hindsight=False), panel(facts, jump, hindsight=False)
        self.assertGreater(before(clean)["rank"].notna().sum(), 30)
        pd.testing.assert_frame_equal(before(clean), before(broken))
        self.assertEqual(set(broken[broken["date"] >= DAYS[900]]["ticker"]), {"X", "Z"})
        self.assertNotIn("Y", set(panel(facts, jump)["ticker"]))  # the original procedure of the 2013-2026 study


class Report(unittest.TestCase):
    """The account must contain exactly the trades of the statistics."""
    def setUp(self):
        n = len(DAYS)
        rise = np.where(np.arange(n) < 805, 50., 60.)
        self.stocks = market(A=rise, B=rise)
        self.spy = market(SPY=np.full(n, 300.)).xs("SPY", axis=1, level=1)
        self.cases = pd.DataFrame({"ticker": ["A", "B"], "rank": [.9, .8], "ret3y": -.1, "day": DAYS[800], "filter": True})

    def row(self, stocks):
        text, v = holdout_run.section("x", outcomes(self.cases, stocks, DAYS), DAYS[[800]], stocks, self.spy)
        return next(x for x in text[text.index("**Egyszerre egy cég**"):] if x.startswith("| befagyasztott")).split(" | "), v

    def test_missing_entry_is_not_replaced_in_the_account(self):
        self.stocks.loc[DAYS[801], (slice(None), "A")] = np.nan
        cells, v = self.row(self.stocks)
        self.assertEqual((cells[1], cells[2]), ("1", "1"))  # A was chosen and counts as a failure
        self.assertEqual((cells[4], cells[6].strip(" |")), ("–", "nem számítható"))
        self.assertEqual((v["trades"], v["trades_failed"]), (1, 1))

    def test_price_error_has_no_net_return(self):
        for k in ("Open", "High", "Low", "Close"):
            self.stocks[k, "A"] = np.where(np.arange(len(DAYS)) < 803, 1, 30) * self.stocks[k, "A"]
        o = outcomes(self.cases, self.stocks, DAYS).set_index("ticker")
        self.assertFalse(o.loc["A", "known"])
        self.assertTrue(np.isnan(o.loc["A", "net"]))
        self.assertEqual(self.row(self.stocks)[0][4], "–")

    def test_known_trade_gives_its_own_drawdown(self):
        self.stocks.loc[DAYS[803], ("Close", "A")] *= .5
        self.stocks.loc[DAYS[803], ("Low", "A")] *= .5
        cells, _ = self.row(self.stocks)
        self.assertEqual((cells[1], cells[2], cells[4]), ("1", "0", "10,0%"))
        self.assertGreater(float(cells[6].strip(" |%").replace(",", ".")), 45)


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

    def test_unknown_first_pick_is_not_replaced(self):
        d = pd.date_range("2014-01-06", periods=30, freq="60D")
        c = pd.concat([pd.DataFrame({"day": d, "ticker": t, "rank": r, "filter": True, "known": k, "failed": False, "net": .1, "exit_day": d + pd.Timedelta(days=20)}) for t, r, k in (("A", 1., False), ("B", .8, True))], ignore_index=True)
        v = verdict(c)
        self.assertEqual((v["unknown"], v["trades"], v["trades_failed"]), (30, 30, 30))
        self.assertFalse(v["goal_met"])
        self.assertTrue(verdict(c.assign(known=True))["goal_met"])

    def test_unknown_counts_against_the_rule_on_both_sides(self):
        c = self.cases(0, 3)
        self.assertEqual(worst_case(c.assign(known=False)).groupby("filter")["failed"].mean().to_dict(), {False: 0, True: 1})

    def test_episode_answer_does_not_assume_independence(self):
        v = verdict(self.cases(0, 3, episodes=29))
        self.assertEqual((v["goal_met"], v["goal_by_episode"], v["failed_episodes"]), (True, True, 0))
        packed = self.cases(0, 3, episodes=29)
        packed["day"] = pd.Timestamp("2014-01-06") + (packed["day"] - packed["day"].min()) / 200 * 25  # the same trades inside one long crisis
        packed["exit_day"] = packed["day"] + pd.Timedelta(days=5)
        far = packed.assign(day=packed["day"] + pd.Timedelta(days=4000), exit_day=packed["exit_day"] + pd.Timedelta(days=4000))
        few = verdict(pd.concat([packed, *(far.assign(day=far["day"] + pd.Timedelta(days=2000 * i), exit_day=far["exit_day"] + pd.Timedelta(days=2000 * i)) for i in range(4))], ignore_index=True))
        self.assertEqual((few["episodes"], few["goal_met"], few["goal_by_episode"]), (5, True, False))

    def test_bounds(self):
        self.assertAlmostEqual(lower_bound(29, 29), .05 ** (1 / 29))
        self.assertEqual(lower_bound(0, 5), 0)
        hit, net = missing_bankruptcies(pd.DataFrame({"failed": [False] * 10, "net": .1}))
        self.assertAlmostEqual(hit, .1)
        self.assertAlmostEqual(net, .1 / 1.1)


if __name__ == "__main__":
    unittest.main()
