import unittest

import pandas as pd

from paper.dashboard import snapshot
from validation.holdout import FROZEN_ID


class Dashboard(unittest.TestCase):
    day = pd.Timestamp("2027-01-04")
    buy = dict(kind="decision", day="2027-01-04", model_id=FROZEN_ID,
               holdout=True, action="buy", ticker="AAA", close=100., rank=.97)

    def view(self, *events):
        return snapshot(events, self.day, pd.offsets.BDay())

    def test_missing_stale_and_attempt(self):
        for events in ([], [dict(self.buy, day="2026-12-31")],
                       [dict(self.buy, holdout=False)], [dict(self.buy, model_id="other")]):
            self.assertNotIn("ticker", self.view(*events))
        attempt = dict(self.buy, kind="attempt", action="skip", reason="stale_scan")
        self.assertIn("elavult", self.view(attempt)["message"])
        self.assertEqual(self.view(attempt, self.buy)["ticker"], "AAA")

    def test_skip_and_position(self):
        skip = dict(self.buy, action="skip", reason="no_candidate")
        self.assertIn("szűrőknek", self.view(skip)["message"])
        v = self.view(self.buy)
        self.assertAlmostEqual(v["reference"], 110.994475, places=5)
        self.assertEqual(str(v["deadline"]), "2027-07-05")
        self.assertNotIn("rank", v)
        holding = dict(skip, reason="holding", open_day="2026-12-31")
        self.assertEqual(self.view(dict(self.buy, day="2026-12-31"), holding)["ticker"], "AAA")

    def test_small_sample_and_unknown(self):
        events = []
        for i in range(10):
            b = dict(self.buy, day=str((self.day - pd.offsets.BDay(i+1)).date()))
            events.extend([b, dict(b, kind="result", recorded_day="2027-01-04", status="target" if i else "unknown")])
        self.assertIsNone(self.view(*events[:2])["lower"])
        v = self.view(*events)
        self.assertEqual((v["closed"], v["hits"], v["unknown"]), (10, 9, 1))
        self.assertLess(v["lower"], .9)


    def test_as_of(self):
        result = dict(self.buy, kind="result", status="target")
        for extra in ({}, {"recorded_day":"2027-01-05"},
                      {"recorded_at":"2027-01-05T05:30:00Z"}):
            self.assertEqual(self.view(self.buy), self.view(self.buy, dict(result, **extra)))
        same = dict(result, recorded_at="2027-01-05T02:00:00Z")
        self.assertEqual(self.view(self.buy, same)["hits"], 1)

    def test_explanation_and_missing_source(self):
        event = dict(self.buy, reason="first_ranked", scan_date=self.buy["day"])
        self.assertNotIn("ticker", self.view(event))
        self.assertIn("explanation", self.view(dict(event, snapshot_id="sample")))
        self.assertNotIn("ticker", self.view(dict(event, snapshot_id="sample", scan_date="2027-01-03")))
        hold = dict(event, day="2027-01-04", action="skip", reason="price_gap", open_day="2026-12-31")
        self.assertNotIn("explanation", self.view(dict(self.buy, day="2026-12-31"), hold))
