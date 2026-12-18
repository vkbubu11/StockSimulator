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
