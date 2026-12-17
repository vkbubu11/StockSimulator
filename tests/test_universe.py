from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import pandas as pd

from data_pipeline.universe import cases, membership, read_events, summary
from research.universe_cases import build


class UniverseTests(unittest.TestCase):
    def setUp(self):
        self.days = pd.bdate_range("2014-01-01", periods=330)
        self.bars = pd.DataFrame(dict(Open=100., High=103., Low=98.,
                                      Close=100 + np.arange(330) % 2, Volume=20000), index=self.days)
        self.pick = pd.Series(False, index=self.days)
        self.pick.iloc[70] = True
        self.events = pd.DataFrame({
            "effective": self.days[[0, 75]], "known": self.days[[60, 80]],
            "state": ["member", "bankrupt"]})

    def test_future_jump_keeps_signal(self):
        before = cases("ABC", self.bars, self.pick)
        self.bars.iloc[75, :4] *= 15
        after = cases("ABC", self.bars, self.pick)
        keys = ["day", "ticker", "rv", "dv", "membership"]
        pd.testing.assert_frame_equal(before[keys], after[keys])
        self.assertEqual(before.f10.item(), 999)
        self.assertTrue(after.price_break.item())
        self.assertTrue(after.f10.isna().all())
        self.assertTrue(after.e126.isna().all())
        self.bars.loc[self.days[71], "High"] = 115
        self.assertEqual(cases("ABC", self.bars, self.pick).f10.item(), 1)

    def test_internal_gap_preserves_calendar(self):
        bars = self.bars.drop(self.days[73])
        bars.loc[self.days[196], "High"] = 112
        row = cases("ABC", bars, self.pick).iloc[0]
        self.assertTrue(row.gap_126)
        self.assertEqual(row.f10, 126)
        self.assertEqual(row.e126, 0)
        self.assertTrue(np.isnan(row.mae))
        bars.loc[self.days[196], "High"] = 103
        bars.loc[self.days[197], "High"] = 112
        self.assertEqual(cases("ABC", bars, self.pick).f10.item(), 127)

    def test_break_after_horizon_does_not_invalidate_exit(self):
        self.bars.iloc[197, :4] *= 15
        row = cases("ABC", self.bars, self.pick).iloc[0]
        self.assertFalse(row.price_break)
        self.assertEqual(row.e126, 0)
        self.assertTrue(np.isnan(row.f10))

    def test_bankruptcy_preserves_entry(self):
        rows = cases("ABC", self.bars.iloc[:75], self.pick, self.events)
        self.assertEqual(rows.membership.item(), "member")
        self.assertEqual(rows.sessions_observed.item(), 4)
        self.assertEqual(rows.followup.item(), "bankrupt")
        self.assertTrue(rows.e126.isna().all())
        self.assertEqual(summary(rows)["unknown_target10_126"], 1)

    def test_gap_cannot_shift_entry(self):
        rows = cases("ABC", self.bars.drop(self.days[71]), self.pick)
        self.assertEqual(rows.sessions_observed.item(), 0)
        self.assertEqual(rows.followup.item(), "missing_entry")
        self.assertTrue(rows.f10.isna().all())

    def test_observed_hit_survives_censoring(self):
        self.bars.loc[self.days[71], "High"] = 112
        rows = cases("ABC", self.bars, self.pick, self.events)
        self.assertEqual(rows.f10.item(), 1)
        self.assertEqual(summary(rows)["unknown_target10_126"], 0)

    def test_publication_and_effective_dates(self):
        self.events.loc[1, "known"] = self.days[72]
        states = membership(self.days[[59, 60, 74, 75]], self.events)
        self.assertEqual(states.tolist(), ["unknown", "member", "member", "bankrupt"])
        scores = pd.DataFrame({"date": self.days[[68, 71]], "rank": [.4, .9]})
        self.assertEqual(cases("ABC", self.bars, self.pick, scores=scores)["rank"].item(), .4)

    def test_last_signal_has_no_entry_yet(self):
        rows = cases("ABC", self.bars, self.pick.iloc[:71])
        self.assertEqual(rows.followup.item(), "pending")
        self.assertEqual(summary(rows)["membership"], {"unknown": 1})

    def test_exports(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            folder = Path(tmp)
            for name in ("prices_9813", "prices_all"):
                pd.concat({"ABC": self.bars.iloc[:-1].reindex(self.days)}, axis=1).swaplevel(axis=1).to_parquet(folder / (name + ".parquet"))
            pd.DataFrame({"^VIX": 25}, index=self.days).to_parquet(folder / "macro.parquet")
            pd.DataFrame({"ticker": ["ABC"], "date": self.days[:1], "rank": [.7]}).to_parquet(
                folder / "fund_scores.parquet")
            with self.assertRaises(FileNotFoundError):
                build(folder)
            path = folder / "membership.csv"
            path.write_text("ticker,effective,known,state\nABC,2014-01-01,2014-05-01,member\n")
            build(folder)
            report = json.loads((folder / "universe_report.json").read_text())
            audit = pd.read_parquet(folder / "universe_audit.parquet")
            result = pd.read_parquet(folder / "universe_cases.parquet")
            self.assertEqual(audit.day.max(), self.days[-2])
            self.assertEqual(len(result), report["complete_126"])
            self.assertTrue(len(result) > 0)
            self.assertTrue((result.day >= "2014-05-01").all())
            self.assertTrue(result.e126.notna().all())
            self.assertTrue((~audit.eligible).any())
            self.assertEqual(report["eligible"]["incomplete_126"], 126)
            path.write_text(path.read_text() + "ABC,2014-01-01,2014-05-01,excluded\n")
            with self.assertRaises(ValueError):
                read_events(path)
