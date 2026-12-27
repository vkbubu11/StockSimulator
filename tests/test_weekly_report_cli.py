import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from research.run_weekly_control import main, read_inputs


class WeeklyReport(unittest.TestCase):
    def test_parquet_to_report(self):
        dates = pd.bdate_range("2015-12-28", "2016-08-31")
        tickers = list("ABCD")
        rows = [dict(day=d, ticker=t, volume_ratio=2.2, close=110., sma50=105., sma200=100.,
                     depth=.1, vol63=.3, high126=105.) for d in dates[:6] for t in tickers]
        cases = pd.DataFrame(rows)
        price = pd.DataFrame({(f, t): v for f, v in (("Open", 100.), ("High", 115.), ("Low", 95.), ("Close", 100.))
                              for t in tickers}, index=dates)
        price.columns = pd.MultiIndex.from_tuples(price.columns)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c, p, f, o = [root / n for n in ("cases.parquet", "prices.parquet", "coverage.csv", "report.md")]
            cases.to_parquet(c)
            price.to_parquet(p)
            pd.DataFrame({"day": dates, "complete": ["false" if i == 6 else "true" for i in range(len(dates))]}).to_csv(f, index=False)
            main(["--cases", str(c), "--prices", str(p), "--coverage", str(f), "--start", "2015-12-28", "--output", str(o)])
            txt = o.read_text()
            data = json.loads(o.with_suffix(".json").read_text())
            self.assertIn("nem összehasonlítható", txt)
            self.assertEqual(len(data["runs"]), 4)
            self.assertEqual(data["runs"][1]["adaptive"]["metrics"]["counts"][0], 3)
            self.assertIn(str(dates[6].date()), data["runs"][1]["adaptive"]["metrics"]["missing"])
            self.assertGreater(len(data["days"]), len(cases.day.unique()))
            self.assertIn("proxy only", read_inputs(c, p)[-1])

if __name__ == "__main__":
    unittest.main()
