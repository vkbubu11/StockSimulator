import unittest
import numpy as np
import pandas as pd

from data_pipeline.regimes import classify, indicators


class Regimes(unittest.TestCase):
    def test_future_shock(self):
        days = pd.bdate_range("2010-01-01", periods=180)
        price = pd.Series(100. + np.arange(180), index=days)
        closes = pd.DataFrame(dict(a=price, b=300-price, c=np.nan))
        before = indicators(price.iloc[:150], closes.iloc[:150])
        price.iloc[150:] *= 10
        after = indicators(price, closes)
        self.assertEqual(before.breadth.iloc[-1], .5)
        self.assertAlmostEqual(before.trend.iloc[-1], 249/186-1)
        pd.testing.assert_frame_equal(before, after.iloc[:150])
        state = classify(after, days[:100])
        self.assertEqual(state.iloc[0], "unknown")
        pd.testing.assert_series_equal(classify(before, days[:100]), state.iloc[:150])
