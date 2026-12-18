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

    def test_known_needs_a_filing_in_the_next_year(self):
        f = facts(1)
        late = pd.DataFrame([("cash", pd.NaT, Q[-1], 1., Q[-1] + pd.Timedelta(days=600), 1)], columns=f.columns)
        p = panel(pd.concat([f, late]), pd.DataFrame(columns=["cik", "filed"]), pd.Timestamp("2030-01-01"))
        self.assertFalse(p["known"].iloc[-1])  # the next filing came 560 days later: not within a year
        self.assertTrue(p["known"].iloc[-2])  # the next quarter was filed 90 days later
        e = pd.DataFrame({"cik": [1, 1], "filed": [Q[3] + pd.Timedelta(days=41), Q[3] + pd.Timedelta(days=41)]})
        q = panel(f, e, pd.Timestamp("2030-01-01"))
        self.assertFalse(q["event"].iloc[-1])  # a bankruptcy on the decision day itself is not after it
        self.assertTrue(q["event"].iloc[-2])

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

    def test_scaling_uses_earlier_rows_only(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parents[1] / "research"))
        from distress_report import model_risk
        r = np.random.default_rng(0)
        days = pd.Timestamp("2011-01-03") + pd.to_timedelta(np.repeat(np.arange(0, 3650, 10), 20), unit="D")
        p = pd.DataFrame({k: r.normal(0, 1, len(days)) for k in ("lev", "neg_equity", "cash_assets", "runway", "cop", "roa_t", "issue", "log_assets")}).assign(day=days, known=True)
        p["event"] = p["lev"] + r.normal(0, 1, len(p)) > 2.5
        a = model_risk(p)
        b = model_risk(p.assign(lev=np.where(p["day"] >= "2019-01-01", p["lev"] * 1000, p["lev"])))
        early = p["day"] < "2019-01-01"
        pd.testing.assert_series_equal(a[early], b[early])  # a later extreme value changes no earlier forecast

    def test_caught(self):
        p = pd.DataFrame({"event": [True, True, False, False, False], "known": [True, True, True, True, False]})
        c = caught(p, [True, False, True, False, True])
        self.assertEqual((c["events"], c["alarms"]), (2, 2))
        self.assertEqual((c["caught"], c["false_alarm"]), (.5, .5))  # the unknown alarm is not judged


if __name__ == "__main__":
    unittest.main()
