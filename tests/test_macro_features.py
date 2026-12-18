import unittest

import pandas as pd

from data_pipeline.macro import macro, vintages


class MacroTest(unittest.TestCase):
    def test_delay_revision_and_staleness(self):
        dates = pd.to_datetime(["2020-02-11", "2020-02-12", "2020-02-20", "2020-03-14", "2020-07-01"])
        r = pd.DataFrame(dict(period=["2020-01-01"]*2 + ["2020-02-01", "2020-01-01"],
                              known=["2020-02-12", "2020-02-20", "2020-03-10", "2020-03-12"],
                              inflation=[1., 2., 3., 4.]))
        s = vintages(dates, r)
        self.assertTrue(pd.isna(s.iloc[0]) and pd.isna(s.iloc[-1]))
        self.assertEqual(s.iloc[1:4].tolist(), [1., 2., 3.])
        pd.testing.assert_series_equal(s.iloc[:2], vintages(dates[:2], r.iloc[:1]))
        with self.assertRaises(ValueError):
            vintages(dates, pd.concat([r, r]))

    def test_no_backfill(self):
        days = pd.date_range("2020-02-11", periods=2)
        rates = pd.DataFrame({"^TNX": [2.], "^IRX": [3.]}, index=days[1:])
        out = macro(days, rates)
        self.assertTrue(out.iloc[0].isna().all())
        self.assertEqual(out.slope.iloc[1], -1.)
        self.assertTrue(out.inflation.isna().all())
