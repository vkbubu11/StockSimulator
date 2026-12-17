import unittest

import numpy as np
import pandas as pd

from risk.downside import FEATURES, FILED, PRICE, at_coverage, attach_filed, daily_ranks, price_features, select

DAYS = pd.bdate_range("2018-01-01", periods=900)


def bars(seed=0):
    r = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(r.normal(0, .03, len(DAYS))))
    o = c * np.exp(r.normal(0, .01, len(DAYS)))
    return pd.DataFrame({"Open": o, "High": np.maximum(o, c) * 1.01, "Low": np.minimum(o, c) * .99, "Close": c, "Volume": 1e6}, DAYS)


class Downside(unittest.TestCase):
    def test_price_inputs_do_not_use_later_bars(self):
        x, market = bars(), bars(1)["Close"]
        f = price_features(x, market)
        self.assertEqual(list(f), list(PRICE))
        self.assertTrue(f.iloc[800].notna().all())
        y, m = x.copy(), market.copy()
        y.iloc[801:] *= 7
        m.iloc[801:] *= 3
        pd.testing.assert_frame_equal(f.iloc[:801], price_features(y, m).iloc[:801])

    def test_downside_share_and_gaps(self):
        x = bars()
        x["Close"] = 100 * 1.001 ** np.arange(len(x))  # only rises
        x["Open"] = x["Close"].shift().fillna(100)
        x.iloc[700, x.columns.get_loc("Open")] *= .9
        f = price_features(x, bars(1)["Close"]).iloc[750]
        self.assertAlmostEqual(f["down_vol"], 0)
        self.assertAlmostEqual(f["down_share"], 0)
        self.assertEqual(f["gap_down"], 1)

    def test_filing_must_be_known(self):
        day0 = (DAYS[400] - pd.Timestamp("1970-01-01")).days
        panel = pd.DataFrame({k: [1., 2.] for k in FILED}).assign(date=DAYS[[401, 421]], t=[day0, day0 + 25])
        cases = pd.DataFrame({"day": DAYS[[400, 401, 420, 421, 899]]})
        got = attach_filed(cases, panel)["issue"].tolist()
        self.assertTrue(np.isnan(got[0]) and np.isnan(got[4]))  # before the filing; and too old
        self.assertEqual(got[1:4], [1, 1, 2])
        with self.assertRaises(ValueError):
            attach_filed(cases, panel.assign(t=day0 + 60))

    def test_missing_input_is_neutral(self):
        c = pd.DataFrame({k: [1., 2., 3., np.nan] for k in FEATURES}).assign(day=DAYS[0])
        self.assertTrue((daily_ranks(c).iloc[3] == 0).all())

    def test_same_coverage(self):
        c = pd.DataFrame({"day": DAYS[[0] * 4 + [1]], "ticker": list("ABCDA"), "loss": [True, False, True, False, True], "failed": False,
                          "known": True, "ambiguous": False})
        r = at_coverage(c, [.9, .1, .2, .2, .5], .5)
        self.assertEqual(r["kept"].tolist(), [False, True, True, False, True])  # tie of C and D by ticker; a day keeps at least one
        self.assertAlmostEqual(r["coverage"], .6)
        self.assertAlmostEqual(r["missed"], 2 / 3)
        self.assertAlmostEqual(r["false_alarm"], .5)

        c["ambiguous"] = [False, True, False, False, False]
        low, high = at_coverage(c, [.9, .1, .2, .2, .5], .5)["loss_kept"]
        self.assertAlmostEqual(low, 2 / 3)
        self.assertAlmostEqual(high, 1)

    def test_other_companys_later_data_error_changes_nothing(self):
        c = pd.DataFrame({k: [3., 1., 2.] for k in FEATURES}).assign(day=DAYS[0], ticker=list("CAB"), loss=False, failed=False, ambiguous=False, known=True)
        later = c.assign(known=[True, True, False])  # B's outcome turns out to be unknown months later
        pd.testing.assert_frame_equal(daily_ranks(c), daily_ranks(later))
        self.assertEqual(select(c, 0., .75).tolist(), [False, True, True])
        self.assertEqual(at_coverage(later, 0., .75)["kept"].tolist(), [False, True, True])
        self.assertEqual(at_coverage(later, 0., .75)["coverage"], .5)


if __name__ == "__main__":
    unittest.main()
