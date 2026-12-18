import unittest

import pandas as pd

from research.loss_calibration import forecasts, report
from risk.downside import FEATURES


class LossCalibration(unittest.TestCase):
    def test_signal_only_and_no_label_leakage(self):
        days = pd.to_datetime(["2013-01-01", "2014-01-01", "2015-01-01", "2015-02-01",
                               "2016-12-01", "2017-01-01", "2017-02-01", "2017-03-01"])
        d = pd.DataFrame(0., index=range(len(days)), columns=FEATURES + ["neg_equity", "runway"])
        d = d.assign(day=days, deadline=days + pd.Timedelta(days=180), ticker="A",
                     signal=True, known=True, ambiguous=False, loss=False)
        d.loc[[1, 2, 5], "loss"] = True
        d.loc[[3, 6], "ambiguous"] = True
        d.loc[7, "signal"] = False
        results = dict(forecasts(d))
        self.assertEqual(len(results), 2)
        for z in results.values():
            self.assertEqual(list(z.index), [5, 6])
            self.assertTrue(pd.isna(z.actual.iloc[1]))
            self.assertAlmostEqual(z.calibrated.iloc[0], 2 / 3)
        self.assertEqual(report(d).count("Brier előtte"), 2)
        self.assertEqual(report(d.assign(signal=False)).count("Nincs értékelhető"), 2)
        d.loc[2, "known"] = False
        with self.assertRaisesRegex(ValueError, "2017"):
            list(forecasts(d))
