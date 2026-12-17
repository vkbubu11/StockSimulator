import unittest

import numpy as np
import pandas as pd

from validation.splits import complete_sessions, last_mature_day


class MatureWindow(unittest.TestCase):
    def setUp(self):
        self.days = pd.bdate_range("2025-01-01", periods=200)
        self.closes = pd.DataFrame(100.0, self.days, [f"S{i}" for i in range(10)])

    def test_full_last_day(self):
        s = complete_sessions(self.closes)
        day = last_mature_day(s)
        self.assertEqual(len(s[s > day]), 126)  # exactly one window; a day later would have 125
        self.assertEqual(day, self.days[-127])

    def test_partial_last_day_is_dropped(self):
        self.closes.iloc[-1, 1:] = np.nan
        self.assertEqual(last_mature_day(complete_sessions(self.closes)), self.days[-128])


if __name__ == "__main__":
    unittest.main()
