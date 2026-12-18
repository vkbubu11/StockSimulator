import json
import unittest

from data_pipeline.directory import HEADERS, audit


def directory(name, *rows):
    footer = "File Creation Time: 1218202603:01|||||||"
    return "\r\n".join((HEADERS[name], *rows, footer)).encode()


class DirectoryAudit(unittest.TestCase):
    def setUp(self):
        self.nasdaq = directory("nasdaqlisted", "ABC|Example|Q|N|N|100|N|N")
        self.other = directory("otherlisted", "DEF|Stock|N|DEF|N|100|N|DEF",
                               "FND|Fund|N|FND|Y|100|N|FND", "TST|Test|N|TST|Y|100|Y|TST")

    def test_exclusive_counts_and_hash(self):
        result = audit(self.nasdaq, self.other)
        self.assertEqual(result["created"], "2026-12-18T03:01:00")
        self.assertEqual(result["rows"], 4)
        self.assertEqual(result["groups"]["N"], dict(test=1, etf=1, remaining=1))
        self.assertEqual(result["groups"]["NASDAQ"]["remaining"], 1)
        self.assertFalse(result["full_validation"])
        self.assertNotEqual(result["sha256"], audit(self.nasdaq, self.other + b"\n")["sha256"])

    def test_reject_mixed_or_invalid_files(self):
        for other in (self.other.replace(b"03:01", b"04:01"), self.other.split(b"File Creation")[0],
                      self.other.replace(b"DEF", b"abc"), self.other.replace(b"|100|N|", b"|100|?|"),
                      self.other.replace(b"ACT Symbol", b"Symbol"), self.other.replace(b"|Stock|", b"|")):
            with self.assertRaises(ValueError):
                audit(self.nasdaq, other)

    def test_issuer_candidates_are_not_security_matches(self):
        source = dict(fields=["cik", "name", "ticker", "exchange"],
                      data=[[1, "One", "abc", "Nasdaq"], [1, "One", "ABC", None],
                            [2, "Two", "DEF", "NYSE"], [3, "Three", "DEF", "OTC"]])
        result = audit(self.nasdaq, self.other, sec=json.dumps(source).encode())
        self.assertFalse(result["full_validation"])
        self.assertIn("sec", result["sha256"])
        self.assertEqual(result["issuer_candidates"]["NASDAQ"], dict(unique=1, ambiguous=0, missing=0))
        self.assertEqual(result["issuer_candidates"]["N"], dict(unique=0, ambiguous=1, missing=0))
        source["data"] = source["data"][:1]
        reduced = audit(self.nasdaq, self.other, sec=json.dumps(source).encode())
        self.assertEqual(reduced["issuer_candidates"]["N"]["missing"], 1)
        self.assertNotIn("issuer_candidates", audit(self.nasdaq, self.other))

    def test_invalid_sec_data(self):
        for rows in ([], [[True, "One", "ABC", None]], [[1, "One", "", None]]):
            raw = json.dumps(dict(fields=["cik", "name", "ticker", "exchange"], data=rows))
            with self.assertRaises(ValueError):
                audit(self.nasdaq, self.other, sec=raw.encode())
