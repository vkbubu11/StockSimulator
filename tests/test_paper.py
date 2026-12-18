import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from paper.runner import records, run
from sim import TRADING_DAY
from validation.holdout import FROZEN_ID


class PaperTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "paper.sqlite3"
        self.days = pd.date_range("2026-01-05", periods=150, freq=TRADING_DAY)
        self.scan = dict(closed_session=True, lag=756, table=pd.DataFrame([
            dict(ticker=t, h=126, price=10., rv63=.9, dv20=2e6, fund=f, mc=3e9, ret3y=-.1)
            for t, f in [("B", .8), ("A", .9)]]))
        self.bars = pd.DataFrame(dict(Open=10., High=11., Low=9., Close=10.), index=self.days)

    def tick(self, i, vix=26., now=None, **changes):
        day = self.days[i]
        scan = dict(self.scan, date=str(day.date())) | changes
        return run(self.path, day, scan, vix, set(), lambda *args: self.bars, TRADING_DAY,
                   now=now if now is not None else day.tz_localize("UTC") + pd.Timedelta(hours=22))

    def test_repeat_and_concurrency(self):
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(map(len, pool.map(self.tick, [0, 0]))), 1)
        first = records(self.path)[0]
        self.assertEqual((first["ticker"], first["model_id"]), ("A", FROZEN_ID))
        self.assertEqual(self.tick(0, 10.), [])
        holding = self.tick(1)[0]
        self.assertEqual(holding["reason"], "holding")
        self.assertAlmostEqual(holding["open_target"], 11.0994475, places=5)
        self.bars.loc[self.days[2], "High"] = 12.
        result, decision = self.tick(2)
        self.assertEqual((result["day"], result["status"]), (first["day"], "target"))
        self.assertAlmostEqual(result["net"], .1)
        self.assertEqual(decision["action"], "buy")
        self.assertEqual(self.tick(2), [])
        self.assertEqual(records(self.path)[0], first)
        self.assertEqual(len(records(self.path)), 4)
        with self.assertRaises(ValueError):
            self.tick(1)

    def test_gap_then_recovery(self):
        self.tick(0)
        self.bars.loc[self.days[1], "Open"] = float("nan")
        self.bars.loc[self.days[2], "High"] = 12.
        self.assertEqual(self.tick(2)[0]["reason"], "price_gap")
        self.bars.loc[self.days[1], "Open"] = 10.
        result, skip = self.tick(3, 10.)
        self.assertEqual(result["exit_day"], str(self.days[2].date()))
        self.assertEqual(skip["reason"], "no_signal")

    def test_expired(self):
        self.tick(0)
        result, skip = self.tick(145, None)
        self.assertEqual(result["status"], "expired")
        self.assertLess(result["net"], 0)
        self.assertEqual(skip["reason"], "missing_market")

    def test_skips(self):
        self.assertEqual(self.tick(0, closed_session=False)[0]["reason"], "stale_scan")
        self.assertEqual(self.tick(1, table=None)[0]["reason"], "missing_scan_data")
        self.assertEqual(self.tick(2, table=self.scan["table"].assign(fund=.2))[0]["reason"], "no_candidate")
        self.assertTrue(all(e["action"] == "skip" and e["data_id"] for e in records(self.path)))

    def test_daily_command(self):
        from unittest.mock import patch
        from paper.runner import main

        folder = self.path.parent
        (folder / "nasdaq.csv").write_text("Symbol,Name\nA,Alpha\nB,Beta\n")
        scan = dict(self.scan, date=str(self.days[0].date()))
        market = pd.DataFrame({"SPY": [500.], "^VIX": [26.]}, index=self.days[:1])
        with patch("paper.runner.DATA", folder), patch("paper.runner.LOG", self.path), \
                patch("paper.runner.clock", return_value=pd.Timestamp("2026-01-05 22:00Z")), \
                patch("scan.SCAN_FILE", folder / "nasdaq.csv"), patch("joblib.load", return_value=scan), \
                patch("sim.yf_download", return_value={"Close": market}) as download, patch("builtins.print"):
            main()
            main()
            download.assert_called_once()
        self.assertEqual(records(self.path)[0]["ticker"], "A")

    def test_interior_gap(self):
        self.tick(0)
        self.bars.loc[self.days[5], "Open"] = float("nan")
        self.bars.loc[self.days[20], "High"] = 12.
        result, _ = self.tick(20)
        self.assertEqual((result["status"], result["exit_day"]), ("target", str(self.days[20].date())))

    def test_missing_entry_releases_at_deadline(self):
        self.tick(0)
        self.bars.loc[self.days[1], "Open"] = float("nan")
        result, next_pick = self.tick(145)
        self.assertEqual((result["status"], result["net"], next_pick["action"]), ("unknown", None, "buy"))
        self.assertIsNone(result["exit_day"])

    def test_retry_then_buy(self):
        first = self.tick(0, closed_session=False)[0]
        self.assertEqual(first["kind"], "attempt")
        self.assertEqual(self.tick(0, None), [])
        buy = self.tick(0, now="2026-01-06 14:29Z")[0]
        self.assertEqual((buy["action"], buy["holdout"]), ("buy", False))
        self.assertEqual(records(self.path), [first, buy])

    def test_late(self):
        for i, hour in [(0, "14:30"), (1, "18:00")]:
            stamp = f"{self.days[i+1].date()} {hour}Z"
            skip = self.tick(i, now=stamp)[0]
            self.assertEqual((skip["action"], skip["reason"]), ("skip", "late"))
            self.assertNotIn("ticker", skip)
            self.assertEqual(pd.Timestamp(skip["recorded_at"]), pd.Timestamp(stamp))
