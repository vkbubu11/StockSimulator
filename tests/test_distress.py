import unittest

import numpy as np
import pandas as pd

from risk.distress import caught, panel, simple_rule

Q = pd.date_range("2014-03-31", periods=16, freq="QE")


def facts(cik, cash=50., cfo=-10., equity=100., amend=None):
    rows = []
    for e in Q:
        f = e + pd.Timedelta(days=40)
        for item, v in (("rev", 100.), ("gp", 40.), ("ni", -5.), ("cfo", cfo), ("wshares", 10.)):
            rows.append((item, e - pd.Timedelta(days=90), e, v, f))
        for item, v in (("assets", 400.), ("liab", 300.), ("equity", equity), ("cash", cash), ("shares", 10.)):
            rows.append((item, pd.NaT, e, v, f))
    if amend:
        rows.append(("cash", pd.NaT, Q[5], 9999., Q[5] + pd.Timedelta(days=400)))
    return pd.DataFrame(rows, columns=["item", "start", "end", "val", "filed"]).assign(cik=cik)


class Distress(unittest.TestCase):
    def test_events_unknown_and_after_bankruptcy(self):
        f = pd.concat([facts(1), facts(2), facts(3).iloc[:200]])
        e = pd.DataFrame({"cik": [1], "filed": [Q[8] + pd.Timedelta(days=100)]})
        p = panel(f, e, pd.Timestamp("2030-01-01"))
        one = p[p["cik"] == 1]
        self.assertEqual(one["day"].max(), Q[8] + pd.Timedelta(days=41))  # nothing after the bankruptcy filing
        self.assertEqual(int(one["event"].sum()), 2)  # the two filings within 182 days before it
        self.assertFalse(p[p["cik"] == 2]["event"].any())
        quiet = p[p["cik"] == 3]
        self.assertFalse(quiet["known"].iloc[-1])  # stopped filing: unknown, not a success
        self.assertTrue(quiet["known"].iloc[0])

    def test_amendment_does_not_rewrite_history(self):
        a, b = panel(facts(1), facts(1).iloc[:0][["cik", "filed"]], pd.Timestamp("2030-01-01")), panel(facts(1, amend=True), facts(1).iloc[:0][["cik", "filed"]], pd.Timestamp("2030-01-01"))
        pd.testing.assert_series_equal(a["cash_assets"], b["cash_assets"])

    def test_ratios_and_rule(self):
        p = panel(pd.concat([facts(1), facts(2, cash=15., cfo=-40.), facts(3, equity=-1.), facts(4, cfo=10.)]), pd.DataFrame(columns=["cik", "filed"]), pd.Timestamp("2030-01-01"))
        last = p.groupby("cik").last()
        self.assertAlmostEqual(last.loc[1, "runway"], 5)  # 50 cash, 40 burnt a year
        self.assertAlmostEqual(last.loc[1, "cash_assets"], .125)
        self.assertEqual(simple_rule(last).tolist(), [0, 1, 1, 0])
        self.assertEqual(last.loc[4, "runway"], 40)  # no burn

    def test_caught(self):
        p = pd.DataFrame({"event": [True, True, False, False, False], "known": [True, True, True, True, False]})
        c = caught(p, [True, False, True, False, True])
        self.assertEqual((c["events"], c["alarms"]), (2, 2))
        self.assertEqual((c["caught"], c["false_alarm"]), (.5, .5))  # the unknown alarm is not judged


if __name__ == "__main__":
    unittest.main()
