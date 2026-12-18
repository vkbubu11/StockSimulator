import unittest

from data_pipeline.coverage import audit


class CoverageTest(unittest.TestCase):
    def setUp(self):
        self.row = dict(date="2010-01-04", id="1", ticker="ABC", exchange="NYSE",
                        matched="0", event="bankrupt", payout="")

    def test_reuse_and_missing_bankruptcy(self):
        second = dict(self.row, date="2010-04-01", id="2", matched="1", event="")
        third = dict(second, date="2011-01-03", exchange="NASDAQ", ticker="DEF",
                     event="delisted", payout="known")
        a, b = audit([self.row, second, third])["groups"]
        self.assertEqual((a["securities"], a["coverage"], a["unknown_payout"],
                          a["bankrupt"]), (2, .5, 1, 1))
        self.assertEqual((b["year"], b["exchange"], b["delisted"], b["unknown_payout"]),
                         (2011, "NASDAQ", 1, 0))

    def test_fail_closed(self):
        self.assertFalse(audit([])["full_validation"])
        self.assertFalse(audit([dict(self.row, matched="1", payout="known")])["full_validation"])
        for change in (dict(id="2"), dict(date="2010-01-05"), dict(date="2009-01-05")):
            with self.assertRaises(ValueError):
                audit([self.row, dict(self.row, **change)])
