import unittest

import numpy as np
import pandas as pd

from data_pipeline.training import FEATURES, inputs, outcomes, splits
from strategy.execution import evaluate_trade
from validation.splits import HOLDOUT_START


class TrainingTest(unittest.TestCase):
    def setUp(self):
        self.cal = pd.bdate_range("2018-01-02", periods=350)
        self.bars = pd.DataFrame(100., index=self.cal, columns=["Open", "High", "Low", "Close"])

    def labels(self, end=-1):
        return outcomes(self.cal[:1], self.bars, self.cal, self.cal[end]).iloc[0]

    def test_unknown_pending_and_expiry(self):
        self.assertEqual(self.labels().expired, 1)
        self.bars.iloc[2] = np.nan
        self.assertTrue(pd.isna(self.labels().target))
        self.bars.loc[self.cal[1], "High"] = 115.
        self.assertEqual(self.labels().target, 1)
        self.assertTrue(pd.isna(self.labels(3).target))

    def test_execution_parity(self):
        for opening, high, low in [(100, 110, 90), (100, 115, 79), (115, 115, 75),
                                   (75, 115, 75), (100, 101, 80)]:
            self.bars.iloc[3] = [opening, high, low, 100]
            trade = evaluate_trade(self.bars.itertuples(name=None), self.cal[0], self.cal, self.cal[-1])
            row = self.labels()
            self.assertEqual(row.status, trade["raw"])
            self.assertEqual(row.deadline, trade["deadline"])
            if trade["first"][2] == "ambiguous":
                self.assertTrue(pd.isna(row.loss20))
            else:
                self.assertEqual(row.loss20, int(trade["first"][2] == "loss_first"))

    def test_no_future_fields(self):
        frame = pd.DataFrame(dict(day=[self.cal[0], HOLDOUT_START], ticker="A",
                                  membership="unknown", f10=5, **dict.fromkeys(FEATURES, 1.)))
        x = inputs(frame)
        self.assertEqual(len(x), 1)
        self.assertNotIn("f10", x)
        pd.testing.assert_frame_equal(x, inputs(frame.assign(f10=999)))
        with self.assertRaises(ValueError):
            inputs(pd.concat([frame, frame]))

    def test_purge(self):
        days = pd.to_datetime(["2015-01-02", "2015-12-01", "2017-12-01", "2018-01-01", "2018-02-01"])
        rows = pd.DataFrame(dict(day=days, deadline=days + pd.DateOffset(months=6),
                                 known=[True, True, True, True, False]))
        _, train, cal, test = next(splits(rows, 2018))
        self.assertEqual(np.flatnonzero(train).tolist(), [0])
        self.assertFalse(cal.any())
        self.assertEqual(np.flatnonzero(test).tolist(), [3])
