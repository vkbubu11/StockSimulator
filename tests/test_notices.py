import unittest
from datetime import date

from data_pipeline.notices import read_pages, summary


def page(accession, ciks, day="2024-01-04", total=1):
    row = dict(adsh=accession, form="25-NSE", file_date=day, ciks=ciks)
    return dict(timed_out=False, _shards=dict(failed=0),
                hits=dict(total=dict(value=total, relation="eq"), hits=[{"_source": row}]))


class Notices(unittest.TestCase):
    def read(self, *pages):
        return read_pages(pages, date(2023, 1, 1), date(2024, 12, 31))

    def test_order_duplicates_and_issuer(self):
        a = page("a", ["0001354457", "0000000001"], total=2)
        b = page("b", ["0000000002", "0000876661"], "2023-12-22", 2)
        records = self.read(b, a, a)
        self.assertEqual(records, self.read(a, b))
        self.assertEqual(records[0]["issuer"], "0000000001")
        self.assertIsNone(records[0]["effective"])
        self.assertIsNone(records[0]["payout"])
        self.assertEqual([g["exchange"] for g in summary(records)], ["NYSE", "NASDAQ"])

    def test_additional_venues(self):
        for cik, venue in [("0001143313", "NYSE_AMERICAN"), ("0001143362", "NYSE_ARCA"),
                           ("0001417835", "CBOE_BZX")]:
            with self.subTest(venue=venue):
                row, = self.read(page("a", ["0000000001", cik]))
                self.assertEqual((row["exchange"], row["issuer"]), (venue, "0000000001"))
                mixed, = self.read(page("b", [cik, "0000876661"]))
                self.assertEqual(mixed["exchange"], "OTHER_OR_UNKNOWN")
                self.assertIsNone(mixed["issuer"])

    def test_ambiguous(self):
        for ids in ([], ["0000876661", "0001354457"]):
            row, = self.read(page("a", ids))
            self.assertEqual(row["exchange"], "OTHER_OR_UNKNOWN")
            self.assertIsNone(row["issuer"])

    def test_reject_incomplete_or_conflicting(self):
        a = page("a", [])
        for pages in ([], [page("a", [], total=2)], [a, page("a", ["0000876661"])],
                      [dict(a, timed_out=True)], [page("a", [], "2025-01-01")]):
            with self.assertRaises(ValueError):
                self.read(*pages)
