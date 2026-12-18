import unittest

import pandas as pd

from research.calibration_audit import bands, estimates, report


class CalibrationAudit(unittest.TestCase):
    def test_empty_and_boundary(self):
        self.assertEqual(bands(pd.DataFrame()), [])
        d = pd.DataFrame(dict(day=pd.to_datetime(["2020-01-01"] * 4),
                              calibrated=[.899, .9, .95, 1.], actual=[0, 1, None, 0]))
        rows = bands(d)
        self.assertEqual(sum(r[2] for r in rows[:-1]), 4)
        self.assertEqual(rows[-1][2:5], (3, 2, 1))
        self.assertAlmostEqual(rows[-1][5], .95)
        self.assertEqual(rows[-1][6], .5)
        self.assertIsNone(rows[-1][-1])
        d.loc[3, "day"] = pd.Timestamp("2020-05-01")
        self.assertEqual(list(bands(d)[-1][-1]), [0., 1.])

    def test_purging_and_unseen_test_labels(self):
        days = pd.to_datetime(["2010-01-01", "2011-01-01", "2013-12-01",
                               "2014-03-01", "2015-12-01", "2016-01-01"])
        d = pd.DataFrame(dict(day=days, deadline=days + pd.Timedelta(days=180),
                              ticker="A", known=True, ambiguous=False, rv=1., dv=1e6, dd=.1, rank=.7,
                              vix=30., ret3y=0., mc=3e9, target=[0, 1, 0, 1, 0, 1]))
        self.assertIn("0.11111", report(d.assign(loss20=d.target)))
        z = estimates(d, "target")
        self.assertAlmostEqual(z.raw.iloc[0], .5)
        self.assertAlmostEqual(z.calibrated.iloc[0], 2/3)
        # A double touch in each block must behave like an unknown outcome.
        extra = d.iloc[[0, 3, 5]].assign(ambiguous=True, target=1)
        extra["day"] += pd.Timedelta(days=1)
        mixed = pd.concat([d, extra], ignore_index=True)
        mixed["loss20"] = mixed.target.mask(mixed.ambiguous)
        for event in ("target", "loss20"):
            result = estimates(mixed, event)
            self.assertEqual(len(result), 2)
            self.assertTrue(pd.isna(result.actual.iloc[-1]))
            self.assertAlmostEqual(result.raw.iloc[0], z.raw.iloc[0])
            self.assertAlmostEqual(result.calibrated.iloc[0], z.calibrated.iloc[0])
        d.loc[5, "known"] = False
        unknown = estimates(d, "target")
        self.assertTrue(unknown.actual.isna().all())
        self.assertEqual(unknown.calibrated.iloc[0], z.calibrated.iloc[0])
        with self.assertRaises(ValueError):
            estimates(d, "rank")
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            estimates(d.assign(known=False), "target")
