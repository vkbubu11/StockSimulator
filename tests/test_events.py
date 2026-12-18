import unittest

import numpy as np
import pandas as pd

from risk.events import clean, features, known_session

S = pd.bdate_range("2024-01-01", periods=60)


def filings(*rows):
    return pd.DataFrame(rows, columns=["ticker", "form", "items", "accessionNumber", "filed", "accepted"]).assign(
        filed=lambda x: pd.to_datetime(x["filed"]), accepted=lambda x: pd.to_datetime(x["accepted"]))


class Events(unittest.TestCase):
    def test_after_close_and_weekend_filings_count_from_the_next_session(self):
        k = known_session(pd.Series(pd.to_datetime(["2024-01-03 15:59", "2024-01-03 16:05", "2024-01-06 09:00", None])),
                          pd.Series(pd.to_datetime(["2024-01-03", "2024-01-03", "2024-01-06", "2024-01-03"])), S)
        self.assertEqual([str(S[i].date()) for i in k], ["2024-01-03", "2024-01-04", "2024-01-08", "2024-01-04"])

    def test_early_close(self):
        s = pd.bdate_range("2024-11-25", periods=10)
        k = known_session(pd.Series(pd.to_datetime(["2024-11-29 12:59", "2024-11-29 14:00", "2024-11-27 14:00"])), pd.Series(pd.to_datetime(["2024-11-29"] * 2 + ["2024-11-27"])), s)
        self.assertEqual([str(s[i].date()) for i in k], ["2024-11-29", "2024-12-02", "2024-11-27"])

    def test_duplicate_news_day_is_refused(self):
        news = pd.DataFrame({"date": ["2024-01-10"] * 2, "ticker": "A", "n": 1, "sent_sum": 1.})
        with self.assertRaises(ValueError):
            features(pd.DataFrame({"day": S[[8]], "ticker": "A"}), filings(), news, S)

    def test_amendment_and_duplicate_do_not_change_the_past(self):
        f = filings(("A", "8-K", "2.02", "x1", "2024-01-10", "2024-01-10 08:00"), ("A", "8-K", "2.02", "x1", "2024-01-10", "2024-01-10 08:00"),
                    ("A", "8-K/A", "2.02", "x2", "2024-02-01", "2024-02-01 08:00"))
        self.assertEqual(clean(f)["accessionNumber"].tolist(), ["x1"])
        cases = pd.DataFrame({"day": S[[6, 7, 20, 40]], "ticker": "A"})
        none = pd.DataFrame(columns=["date", "ticker", "n", "sent_sum"])
        out = features(cases, f, none, S)
        self.assertEqual(out["earnings_recent"].tolist(), [0, 1, 0, 0])  # the report of the 10th is known on the 10th, kept 5 sessions
        self.assertEqual(out["days_since_earnings"].tolist()[1:], [0, 13, 33])
        pd.testing.assert_frame_equal(out.iloc[:3], features(cases.iloc[:3], f.iloc[:2], none, S))

    def test_news_counts_from_the_next_session(self):
        news = pd.DataFrame({"date": ["2024-01-10", "2024-01-12"], "ticker": "A", "n": [2, 1], "sent_sum": [1., -1.]})
        cases = pd.DataFrame({"day": S[[7, 8, 9, 14]], "ticker": "A"})  # 5-session window ending at the decision
        out = features(cases, filings(), news, S)
        self.assertEqual(out["news_5"].tolist(), [0, 2, 2, 1])
        self.assertTrue(np.isnan(out["sentiment_5"].iloc[0]))
        self.assertAlmostEqual(out["sentiment_5"].iloc[2], .5)


if __name__ == "__main__":
    unittest.main()
