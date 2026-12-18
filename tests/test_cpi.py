import unittest

import pandas as pd

from data_pipeline.cpi import releases


class CPI(unittest.TestCase):
    def test_snapshot_uses_own_base_and_next_session(self):
        data = pd.DataFrame({"CPI26Q1": [100., 100., 105., None],
                             "CPI26Q2": [200., 110., 106., 121.]},
                            index=["2025:01", "2025:04", "2026:01", "2026:04"])
        r = releases(data)
        self.assertAlmostEqual(r.inflation.iloc[0], 5.)
        self.assertAlmostEqual(r.inflation.iloc[1], 10.)
        self.assertEqual(r.known.iloc[0], pd.Timestamp("2026-02-17"))
        self.assertEqual(r.known.iloc[1], pd.Timestamp("2026-05-18"))
        pd.testing.assert_frame_equal(r.iloc[:1], releases(data.iloc[:, :1]))

    def test_missing_base_and_future_period(self):
        data = pd.DataFrame({"CPI26Q1": [100., 110.]}, index=["2024:12", "2026:01"])
        with self.assertRaisesRegex(ValueError, "No usable"):
            releases(data)
        data.index = ["2025:04", "2026:04"]
        with self.assertRaisesRegex(ValueError, "Invalid CPI"):
            releases(data)
