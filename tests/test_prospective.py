import unittest

import pandas as pd

from validation.prospective import evaluate, freeze


class ProspectiveTest(unittest.TestCase):
    def setUp(self):
        self.model = dict(model_sha="a"*40, committed_at="2027-01-02T01:00:00Z")
        self.days, _, digest = freeze(**self.model)
        self.rows = pd.DataFrame(dict(day=self.days[[0, 60]], ticker=["A", "B"],
                                      status=["target", "unknown"]))
        self.args = dict(last_used="2026-12-31", as_of="2030-07-10", fingerprint=digest, **self.model)

    def test_sensitivity(self):
        r = evaluate(self.rows, self.days, **self.args)
        self.assertEqual((r["frequency"], r["unknown"]), (2/len(self.days), 1))
        self.assertEqual((r["worst"]["episodes"], r["worst"]["rate"], r["best"]["rate"]),
                         (2, .5, 0))
        self.assertIsNone(evaluate(self.rows.iloc[:0], self.days, **self.args)["worst"])

    def test_calendar(self):
        self.assertEqual(str(self.days[0].date()), "2027-01-04")
        with self.assertRaises(ValueError):
            evaluate(self.rows, self.days[:-1], **self.args)

    def test_no_reuse(self):
        for change in (dict(last_used=self.days[0]), dict(model_sha="b"*40), dict(last_used=None),
                       dict(as_of="2030-06-30")):
            with self.assertRaises(ValueError):
                evaluate(self.rows, self.days, **(self.args | change))
        for value in ("2026-12-18", "2027-04-01"):
            with self.assertRaises(ValueError):
                evaluate(self.rows.assign(day=value), self.days, **self.args)
