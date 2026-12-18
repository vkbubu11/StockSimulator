import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from risk.models import INPUTS, design, fit, load, save, score

sys.path.insert(0, str(Path(__file__).parents[1] / "research"))
from model_compare import forecasts, pick, sequence  # noqa: E402
from validation.splits import HOLDOUT_START  # noqa: E402


def cases(seed=0, years=range(2012, 2020), per=40):
    r = np.random.default_rng(seed)
    days = pd.DatetimeIndex([pd.Timestamp(y, m, 10) for y in years for m in (2, 5, 9)]).repeat(per)
    d = pd.DataFrame({"day": days, "ticker": [f"T{i}" for i in range(len(days))], "rv": r.uniform(.8, 2, len(days)), "dv": r.uniform(1e6, 1e9, len(days)), "dd": -r.random(len(days)),
                      "rank": np.where(days.year < 2014, np.nan, r.random(len(days))), "vix": 30., "ret3y": r.normal(0, .5, len(days)), "mc": np.where(days.year < 2014, np.nan, 1e10)})
    good = r.random(len(d)) < .7 + .25 * (d["ret3y"] < 0)
    return d.assign(deadline=d["day"] + pd.DateOffset(months=6), known=True, status=np.where(good, "target", "expired"))


class Models(unittest.TestCase):
    def test_design_flags_missing_fundamentals(self):
        x = design(cases().iloc[[0, -1]])
        self.assertEqual(list(x), INPUTS)
        self.assertEqual(x[["no_rank", "no_mc"]].to_numpy().tolist(), [[1, 1], [0, 0]])
        self.assertFalse(x.isna().any().any())

    def test_saved_model_gives_the_same_answers(self):
        d = cases()
        for kind in ("logistic", "trees"):
            m = fit(kind, d, d["status"] == "target")
            with tempfile.TemporaryDirectory() as tmp:
                save(m, Path(tmp) / "m.joblib")
                np.testing.assert_array_equal(score(load(Path(tmp) / "m.joblib"), d), score(m, d))

    def test_forecasts_ignore_later_outcomes(self):
        d = cases()
        a, _ = forecasts(d)
        later = d.assign(status=np.where(d["day"].dt.year >= 2018, "expired", d["status"]))
        b, _ = forecasts(later)
        early = (d["day"].dt.year == 2016).to_numpy()
        self.assertTrue(a.loc[early].notna().all().all())
        pd.testing.assert_frame_equal(a.loc[early], b.loc[early])  # 2018 outcomes cannot reach the 2016 forecasts

    def test_unknown_finished_cases_are_forecast_open_ones_are_not(self):
        d = cases(years=range(2012, 2027))
        d.loc[d["day"].dt.year == 2016, "known"] = False  # finished, outcome unknown
        d.loc[d["day"] >= "2026-07-01", "deadline"] = HOLDOUT_START  # still open at the holdout
        p, _ = forecasts(d)
        self.assertTrue(p.loc[(d["day"].dt.year == 2016).to_numpy()].notna().all().all())
        self.assertTrue(p.loc[(d["day"] >= "2026-07-01").to_numpy()].isna().all().all())

    def test_unknown_purchase_blocks_the_next_one(self):
        o = pd.DataFrame({"day": pd.to_datetime(["2020-03-02", "2020-03-20", "2020-09-10"]), "ticker": list("ABC"), "rank": 1., "known": [False, True, True], "failed": False,
                          "exit_day": pd.to_datetime(["2020-09-02", "2020-03-25", "2020-09-20"])})
        q = sequence(o)
        self.assertEqual(q["ticker"].tolist(), ["A", "C"])  # B came while the unknown A still held the money
        self.assertEqual(q["failed"].tolist(), [True, False])

    def test_pick_one_per_day_ties_by_ticker(self):
        d = pd.DataFrame({"day": pd.to_datetime(["2020-03-02"] * 3 + ["2020-03-03"]), "ticker": list("BAAC")})
        self.assertEqual(pick(d, [.9, .9, .1, .5])[["day", "ticker"]].values.tolist(), [[pd.Timestamp("2020-03-02"), "A"], [pd.Timestamp("2020-03-03"), "C"]])


if __name__ == "__main__":
    unittest.main()
