import unittest
from unittest.mock import Mock
import pandas as pd
from paper.dashboard import decision_card
from paper.scan_coverage import PARTIAL_WARNING, coverage_status, show_coverage
from validation.holdout import FROZEN_ID

DAY = pd.Timestamp("2027-01-04")
STAMP = "2027-01-04T22:00:00"
SCAN = dict(date="2027-01-04", created=STAMP, closed_session=True, lag=756,
            tickers=3, coverage=dict(requested=4, ok=3, short=1, stale=0, missing=0, invalid_price=0, error=0))
BUY = dict(kind="decision", day="2027-01-04", holdout=True, model_id=FROZEN_ID,
           action="buy", reason="first_ranked", ticker="AAA", close=100., scan_date="2027-01-04",
           scan_created=STAMP, snapshot_id="test", excluded={"company": 2})


class CoverageCard(unittest.TestCase):
    def card(self, events, scan):
        return decision_card(events, DAY, pd.offsets.BDay(), scan)

    def test_scanner_contract_and_legacy(self):
        self.assertEqual(coverage_status(SCAN)[0], "eligible")
        self.assertEqual(coverage_status({})[0], "unknown")
        self.assertEqual(coverage_status(dict(SCAN, tickers=5))[0], "unknown")
        bad = dict(SCAN, coverage=dict(SCAN["coverage"], ok=2))
        self.assertEqual(coverage_status(bad)[0], "unknown")
        st = Mock()
        show_coverage(st, {})
        st.warning.assert_called_once()

    def test_valid_buy(self):
        v = self.card([BUY], SCAN)
        self.assertEqual(v["ticker"], "AAA")
        self.assertIn("explanation", v)
        self.assertEqual(v["coverage_status"], "eligible")
        self.assertIsNone(v["coverage_warning"])
        self.assertEqual(v["excluded"], {"company": 2})

    def test_opening_window_expiry(self):
        before = pd.Timestamp("2027-01-05T14:29:00Z")
        after = pd.Timestamp("2027-01-05T14:30:00Z")
        self.assertIn("explanation", decision_card([BUY], DAY, pd.offsets.BDay(), SCAN, now=before))
        v = decision_card([BUY], DAY, pd.offsets.BDay(), SCAN, now=after)
        self.assertNotIn("explanation", v)
        self.assertIn("lezárult", v["message"])

    def test_bad_source_hides_new_buy(self):
        for scan in ({}, dict(SCAN, date="2027-01-03"),
                     dict(SCAN, closed_session=False), dict(SCAN, lag=0),
                     dict(SCAN, coverage=dict(SCAN["coverage"], ok=0)),
                     dict(SCAN, tickers=5)):
            with self.subTest(scan=scan):
                v = self.card([BUY], scan)
                self.assertNotIn("ticker", v)
                self.assertNotIn("explanation", v)
                self.assertIn("nem igazolható", v["message"])

    def test_partial_authenticated_scan(self):
        for fault in ("stale", "error", "missing", "invalid_price"):
            counts = dict(SCAN["coverage"], requested=3418, ok=3114, short=303)
            counts[fault] = 1
            scan = dict(SCAN, tickers=3114, coverage=counts)
            with self.subTest(fault=fault):
                v = self.card([BUY], scan)
                self.assertEqual(v["ticker"], "AAA")
                self.assertIn("rendelkezésre álló listában", v["explanation"])
                self.assertEqual(v["coverage_status"], "partial")
                self.assertEqual(v["coverage_warning"], PARTIAL_WARNING)
                st = Mock()
                show_coverage(st, scan)
                self.assertIn(PARTIAL_WARNING, st.warning.call_args.args[0])
                # Even a valid partial scan cannot turn an expired decision into a new signal.
                expired = decision_card([BUY], DAY, pd.offsets.BDay(), scan,
                                        now=pd.Timestamp("2027-01-05T14:30:00Z"))
                self.assertNotIn("explanation", expired)
                self.assertIn("lezárult", expired["message"])

    def test_refreshed_scan_hides_new_buy(self):
        for scan in (dict(SCAN, created="other"),
                     dict(SCAN, created="other", coverage=dict(SCAN["coverage"], short=0, stale=1))):
            v = self.card([BUY], scan)
            self.assertNotIn("ticker", v)
            self.assertNotIn("explanation", v)
            self.assertIn("döntés óta frissült", v["message"])

    def test_legacy_or_forged_buy(self):
        for event in (dict(BUY, snapshot_id=None), dict(BUY, scan_created=None)):
            self.assertNotIn("ticker", self.card([event], SCAN))

    def test_holding_and_price_gap_not_new_buy(self):
        old = dict(BUY, day="2026-12-31")
        for reason in ("holding", "price_gap"):
            hold = dict(BUY, action="skip", reason=reason, open_day=old["day"])
            v = self.card([old, hold], {})
            self.assertEqual(v["ticker"], "AAA")
            self.assertNotIn("explanation", v)
            self.assertIn("Nincs új vétel", v["message"])


if __name__ == "__main__":
    unittest.main()
