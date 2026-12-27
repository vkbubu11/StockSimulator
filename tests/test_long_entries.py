import unittest

import numpy as np
import pandas as pd

from research.long_entries import CFG, choose, eligible_cases, matched, one_company, outcomes, pick_rule, report, sessions, valid
from risk.downside import EPOCH, FILED
from strategy.execution import evaluate_trade
from strategy.long_entries import Breakout, Pullback, features, score, signals

DAYS = pd.bdate_range("2018-01-01", periods=700)


def bars(seed=0, vol=.03):
    r = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(r.normal(0, vol, len(DAYS))))
    o = c * np.exp(r.normal(0, .01, len(DAYS)))
    return pd.DataFrame({"Open": o, "High": np.maximum(o, c) * 1.01, "Low": np.minimum(o, c) * .99, "Close": c, "Volume": r.uniform(1e6, 3e6, len(DAYS))}, DAYS)


class LongEntries(unittest.TestCase):
    def test_inputs_do_not_use_later_bars(self):
        x = bars()
        y = x.copy()
        y.iloc[501:] *= 7
        f = features(x)
        self.assertTrue(f.iloc[500].notna().all())
        pd.testing.assert_frame_equal(f.iloc[:501], features(y).iloc[:501])

    def test_rules(self):
        base = dict(close=110., sma50=105., sma200=100., depth=.1, volume_ratio=2., vol63=.5, high63=109., high126=112., high252=112.)
        f = pd.DataFrame([base, base | dict(sma50=99.), base | dict(depth=.04), base | dict(vol63=np.nan), base | dict(volume_ratio=1.4), base | dict(depth=.2)])
        self.assertEqual(score(f, Pullback(.05, .4)).notna().tolist(), [True, False, False, False, True, True])
        self.assertEqual(score(f, Breakout(63, 1.5, .4)).notna().tolist(), [True, True, True, False, False, True])
        self.assertFalse(score(f, Breakout(126, 1.5)).notna().any())
        s = signals("2020-01-02", f.assign(ticker=list("FEDCBA")), Pullback(.05))
        self.assertEqual(s["ticker"].tolist(), ["A", "B", "F"])
        self.assertEqual(s["reason"][0], "Emelkedő trendben visszahúzódott: a záróár 20,0%-kal van a 20 napos csúcs alatt, de 10,0%-kal a 200 napos átlag fölött.")
        self.assertIn("a szokásos 2,0-szerese.", signals("2020-01-02", f.assign(ticker=list("FEDCBA")), Breakout(63, 1.5))["reason"][0])

    def test_outcomes_agree_with_the_shared_trade_rule(self):
        full = DAYS.union(pd.bdate_range(DAYS[-1] + pd.Timedelta(days=1), periods=200))
        seen = set()
        for seed, vol in ((0, .03), (1, .004), (2, .01)):
            x = bars(seed, vol)
            x.iloc[[50, 300]] = np.nan
            got, rows = outcomes(x, DAYS, full), list(x.dropna()[["Open", "High", "Low", "Close"]].itertuples(name=None))
            for i in [*range(0, 690, 23), 49, 698, 699]:
                t = evaluate_trade(rows, DAYS[i], full, DAYS[-1], CFG)
                self.assertEqual((got["raw"].iloc[i], got["deadline"].iloc[i]), (t["raw"], t["deadline"]), (seed, i))
                seen.add(t["raw"])
                if t["exit_day"] is not None:
                    self.assertEqual(got["exit_day"].iloc[i], t["exit_day"])
                    self.assertAlmostEqual(got["gross"].iloc[i], t["exit_price"] / t["entry_price"] - 1)
        self.assertEqual(seen, {"target", "expired", "open", "missing_entry", "pending_entry"})

    def test_rule_is_chosen_from_closed_trades_only(self):
        days = pd.bdate_range("2020-01-06", periods=60)
        def run(n, hits):
            t = pd.DataFrame({"day": days[:n], "deadline": days[:n] + pd.Timedelta(days=5), "known": True, "net": .09})
            return t.assign(raw=np.where(np.arange(n) % 10 < hits, "target", "expired"))
        a, b = Pullback(.05), Pullback(.1)
        runs = {a: run(60, 6).iloc[::2], b: run(60, 8).iloc[::2]}
        self.assertEqual(pick_rule(runs, days, days[40]), b)
        late = runs[b]["deadline"] >= days[40]
        changed = runs[b].assign(raw=runs[b]["raw"].where(~late, "expired"))
        self.assertEqual(pick_rule({a: runs[a], b: changed}, days, days[40]), b)
        self.assertEqual(pick_rule({a: runs[a], b: runs[b].iloc[::3]}, days, days[40]), a)  # too few signals a week

    def test_held_company_is_skipped_and_control_excludes_it(self):
        days = pd.bdate_range("2020-01-06", periods=3)
        d = pd.DataFrame([dict(day=day, ticker=t, close=110., sma50=105., sma200=100., depth=.1, volume_ratio=2., vol63=v, exit_day=days[2], known=True,
                               raw=raw, gross=.1 if raw == "target" else -.5, net=.09 if raw == "target" else -.51)
                          for day in days for t, v, raw in (("A", .5, "target"), ("B", .6, "expired"))])
        t, _ = choose(d, days, lambda day: Pullback(.05, .4))
        self.assertEqual(list(zip(t["day"], t["ticker"])), [(days[0], "A"), (days[0], "B")])
        self.assertEqual(matched(d, dict(tuple(d.groupby("day"))), t)["hit"].tolist(), [0., 1.])

    def test_a_week_without_an_eligible_company_stays_in_the_calendar(self):
        days = pd.bdate_range("2020-01-06", periods=20)
        x = pd.DataFrame({"Open": 100., "High": 101., "Low": 99., "Close": 100.}, days)
        x.loc[days[10], "High"] = 111.
        P = pd.concat({(k, t): x[k] for k in x for t in "ABC"}, axis=1)
        macro = pd.DataFrame({"^GSPC": 1.}, days.append(pd.DatetimeIndex(["2020-02-03"]))).drop(days[7])  # one exchange holiday
        close = P["Close"].copy()
        close.loc[days[[3, 19]], ["A", "B"]] = np.nan  # a hole inside and a partly downloaded last day
        covered = sessions(close, macro)
        self.assertEqual(covered.index.tolist(), days.delete([7, 19]).tolist())
        self.assertEqual(covered.index[~covered].tolist(), [days[3]])
        covered[:] = True
        # the only signal is on the last day of week 1; nobody is eligible afterwards, the next open is still day 5
        t = pd.DataFrame([dict(day=days[4], ticker="A", known=True, raw="target", gross=.1, net=.09)])
        r, book = report(t, covered, P, covered.index.union(pd.bdate_range("2020-02-03", periods=200)))
        self.assertEqual((r["counts"], r["empty"], len(r["calendar"])), ([1, 0, 0, 0], 3, 18))
        self.assertEqual(book["orders"]["day"].tolist(), [days[5], days[10]])

    def test_later_prices_do_not_change_earlier_signals(self):
        days = pd.bdate_range("2016-01-01", periods=1200)
        r, tickers, cut = np.random.default_rng(3), list("ABCDEF"), days[900]
        c = 50 * np.exp(np.cumsum(r.normal(.0004, .02, (len(days), len(tickers))), axis=0))
        fields = {"Open": c * .999, "High": c * 1.01, "Low": c * .99, "Close": c, "Volume": r.uniform(1e6, 4e6, c.shape)}
        P = pd.concat({k: pd.DataFrame(v, days, tickers) for k, v in fields.items()}, axis=1)
        macro = pd.DataFrame({"^GSPC": 100., "^VIX": 20.}, days)
        ends = pd.date_range("2016-01-31", days[-1], freq="ME")
        panel = pd.concat([pd.DataFrame({"ticker": t, "date": ends, "mc": 5e9, "rank": .9, **{k: 1. for k in FILED if k not in ("mc", "rank")},
                                         "t": (ends - EPOCH).days - 5}) for t in tickers])
        names = pd.DataFrame({"Symbol": tickers, "Name": "Common Stock"})

        def picks(prices):
            d, covered = eligible_cases(prices, macro, panel, names)
            t = choose(d, covered.index, lambda day: Pullback(.05))[0]
            return t.loc[t["day"] <= cut, ["day", "ticker"]].reset_index(drop=True)
        changed = P.copy()
        changed.loc[changed.index > cut] *= r.uniform(.3, 3, changed.shape[1])
        self.assertGreater(len(picks(P)), 20)
        pd.testing.assert_frame_equal(picks(P), picks(changed))

    def test_a_bar_outside_its_range_or_not_finite_is_missing(self):
        x = bars().head(6)
        x.loc[x.index[1], "Low"] = x.loc[x.index[1], ["Open", "Close"]].min() * 1.001
        x.iloc[2, 0] = np.nan
        x.loc[x.index[3], "High"] = x.loc[x.index[4], "Volume"] = np.inf
        self.assertEqual(valid(x).index.tolist(), DAYS[[0, 5]].tolist())

    def test_one_company_takes_the_best_score_and_counts_unknown_as_failure(self):
        t = pd.DataFrame({"day": DAYS[[0, 0, 9]], "ticker": ["Z", "A", "B"], "raw": ["delisted", "target", "target"], "exit_day": DAYS[[5, 3, 12]], "net": [np.nan, .09, .09]})
        one = one_company(t)
        self.assertEqual((one["ticker"].tolist(), one["failed"].tolist()), (["Z", "B"], [True, False]))


if __name__ == "__main__":
    unittest.main()
