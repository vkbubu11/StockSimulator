import unittest

import pandas as pd

from validation.prospective import evaluate


class ProspectiveTest(unittest.TestCase):
    def setUp(self):
        self.days = ["2027-01-04", "2027-01-05", "2027-04-01"]
        self.rows = pd.DataFrame(dict(day=self.days[::2], ticker=["A", "B"],
                                      status=["target", "unknown"]))
        self.args = dict(last_used="2026-12-31", as_of="2030-07-01")

    def test_sensitivity(self):
        r = evaluate(self.rows, self.days, **self.args)
        self.assertEqual((r["frequency"], r["unknown"]), (2/3, 1))
        self.assertEqual((r["worst"]["episodes"], r["worst"]["rate"], r["best"]["rate"]),
                         (2, .5, 0))
        self.assertIsNone(evaluate(self.rows.iloc[:0], self.days, **self.args)["worst"])

    def test_no_reuse(self):
        for change in (dict(last_used="2027-01-01"), dict(last_used=None),
                       dict(as_of="2030-06-30")):
            with self.assertRaises(ValueError):
                evaluate(self.rows, self.days, **(self.args | change))
        for value in ("2026-12-18", "2027-04-01"):
            with self.assertRaises(ValueError):
                evaluate(self.rows.assign(day=value), self.days, **self.args)
