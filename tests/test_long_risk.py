import unittest

import numpy as np
import pandas as pd

from research.long_risk import CONTROL, difference, forecasts, measure, outcomes
from risk.downside import FEATURES
from validation.splits import non_overlapping


def cases():
    r, days = np.random.default_rng(0), pd.bdate_range("2014-01-01", "2019-12-31")[::5]
    d = pd.DataFrame([(day, t) for day in days for t in "ABCDEF"], columns=["day", "ticker"])
    x = pd.DataFrame(r.random((len(d), len(FEATURES))), columns=FEATURES)
    d = pd.concat([d, x], axis=1)
    d["net"] = np.where(r.random(len(d)) < .8, .1, -.5)
    d["raw"] = np.where(d["net"] > 0, "target", "expired")
    return outcomes(d.assign(deadline=d["day"] + pd.Timedelta(days=183), exit_day=d["day"] + pd.Timedelta(days=60), sessions=r.integers(1, 126, len(d)), known=True, signal=True))


class LongRisk(unittest.TestCase):
    def test_company_is_not_bought_again_while_held(self):
        d = pd.DataFrame({"day": pd.to_datetime(["2020-01-03", "2020-01-01", "2020-01-02", "2020-01-02"]), "ticker": list("AAAB"),
                          "exit_day": pd.to_datetime(["2020-01-09", "2020-01-03", "2020-01-20", "2020-01-05"])}, index=[7, 3, 5, 1])
        self.assertEqual(non_overlapping(d).to_dict(), {7: True, 3: True, 5: False, 1: True})

    def test_delisting_is_a_total_loss(self):
        d = outcomes(pd.DataFrame({"raw": ["target", "expired", "delisted"], "net": [.1, -.39, np.nan]}))
        self.assertEqual(d["net"].tolist(), [.1, -.39, -1.])
        self.assertEqual(d["severe"].tolist(), [False, False, True])

    def test_forecast_uses_only_outcomes_closed_before_the_test_year(self):
        d = cases()
        a = forecasts(d, 2018)
        late = d["deadline"] >= "2018-01-01"
        b = forecasts(d.assign(hit=d["hit"] ^ late, severe=d["severe"] ^ late, net=d["net"].where(~late, -d["net"]), sessions=d["sessions"].where(~late, 999)), 2018)
        year = d["day"].dt.year == 2018
        self.assertTrue(a.loc[year].notna().all().all())
        pd.testing.assert_frame_equal(a[year], b[year])
        self.assertFalse(a[~year & (d["day"].dt.year == 2019)].equals(b[~year & (d["day"].dt.year == 2019)]))
        self.assertTrue(a.loc[d["day"].dt.year < 2018].isna().all().all())

    def test_unknown_outcome_is_counted_but_not_replaced(self):
        d = pd.DataFrame({"day": pd.Timestamp("2020-01-01"), "ticker": list("ABCD"), "exit_day": pd.Timestamp("2020-02-01"), "known": [False, True, True, True]})
        k, unknown = measure(d, [0, 1, 2, 3])
        self.assertEqual((k["ticker"].tolist(), unknown), (["B"], 1))

    def test_difference_of_a_group_with_itself_is_zero(self):
        d = cases()
        self.assertEqual(difference(d, d, "severe", 200), (0, 0, 0))
        self.assertAlmostEqual(difference(d[d["severe"]], d[~d["severe"]], "net", 200)[0], -.6)


if __name__ == "__main__":
    unittest.main()
