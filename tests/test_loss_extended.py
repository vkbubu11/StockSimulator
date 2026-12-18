import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from risk.competing import AMBIGUOUS, LOSS, TARGET, first_passage
from risk.distress import distress_inputs

sys.path.insert(0, str(Path(__file__).parents[1] / "research"))
from loss_extended import swaps, with_distress  # noqa: E402

DAYS = pd.bdate_range("2020-01-01", periods=300)
EPOCH = pd.Timestamp("1970-01-01")


class LossExtended(unittest.TestCase):
    def test_gap_and_double_touch_follow_the_shared_rule(self):
        # gap down through the loss level, then the target the same day: the open decides; touching both mid-day is undecidable
        event, _, _ = first_passage([[100, 112], [100, 112]], [[99, 75], [99, 79]], 110, 80, [[100, 78], [100, 100]])
        self.assertEqual(event.tolist(), [LOSS, AMBIGUOUS])
        self.assertEqual(first_passage([[100, 112]], [[99, 85]], 110, 80, [[100, 111]])[0].tolist(), [TARGET])

    def test_swaps_ignore_undecidable_and_unknown(self):
        d = pd.DataFrame({"loss": [True, True, False, False, True], "failed": [False, False, False, True, False],
                          "known": [True, True, True, True, False], "ambiguous": [False, True, False, False, False]})
        old = pd.Series([True, True, True, True, True])
        new = pd.Series([False, False, False, True, False])
        self.assertEqual(swaps(d, old, new), {"filtered_losses": 1, "lost_winners": 1, "added_losses": 0, "regained_winners": 0})

    def test_difference_uses_the_same_cases_as_the_rate(self):
        from downside_report import kept_difference
        d = pd.DataFrame({"day": pd.to_datetime(["2020-03-02"] * 4), "loss": [True, False, True, False], "known": True, "ambiguous": [False, False, True, True]})
        a, b = pd.Series([True, True, False, False]), pd.Series([True, True, True, True])
        v, _ = kept_difference(d.assign(known=d["known"] & ~d["ambiguous"]), a, b)
        self.assertAlmostEqual(v, 0)  # the undecidable rows drop out of both sides: .5 - .5

    def test_distress_known_only_after_filing(self):
        t = (DAYS[100] - EPOCH).days
        panel = pd.DataFrame({"ticker": "A", "date": DAYS[[101, 150]], "t": [t, t + 40], "equity": [-5., 10.], "cash": [10., 10.], "cfo_t": [-40., 8.]})
        d = pd.DataFrame({"day": DAYS[[100, 101, 151, 250]], "ticker": "A", "x": 1})
        out = with_distress(d, panel)
        self.assertTrue(out[["neg_equity", "runway"]].iloc[0].isna().all())  # the day of the filing: not yet known
        self.assertEqual(out[["neg_equity", "runway"]].iloc[1].tolist(), [1., 1.])
        self.assertEqual(out[["neg_equity", "runway"]].iloc[2].tolist(), [0., 40.])
        self.assertTrue(out[["neg_equity", "runway"]].iloc[3].isna().all())  # older than 40 days
        self.assertTrue(np.isnan(distress_inputs(pd.Series([np.nan]), pd.Series([1.]), pd.Series([1.]))["neg_equity"][0]))


if __name__ == "__main__":
    unittest.main()
