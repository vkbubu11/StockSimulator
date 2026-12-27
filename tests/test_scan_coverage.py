import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd

import scan

IDX = pd.bdate_range("2024-01-01", periods=400)
W = {"macro": {}, "vrp": {}, "erp": 0.045, "weights": {}, "intraday": {"overnight": 0.35, "bridge": 0.65}}


def frame(**tickers):
    rng = np.random.default_rng(8)
    walk = lambda s: 100 * np.exp(np.cumsum(rng.normal(0, s, len(IDX))))
    df = pd.DataFrame({"SPY": walk(.01), "^VIX": 20., "^VIX3M": 21., "^VIX6M": 22., "^VIX1Y": 23., "^IRX": 4.}, index=IDX)
    for tk, edit in tickers.items():
        df[tk] = walk(.03)
        if edit:
            df[tk] = edit(df[tk].copy())
    return df


class Reasons(unittest.TestCase):
    def one(self, edit=None):
        return scan.scan_ticker(("A", frame(A=edit), W))

    def test_data_gaps_are_not_errors(self):
        self.assertIsNone(self.one()[1])
        for edit, reason in ((lambda s: s.where(s.index >= IDX[-100]), "short"),
                             (lambda s: s.where(s.index < IDX[-3]), "stale"),
                             (lambda s: s * np.nan, "missing"),
                             (lambda s: s.where(s.index < IDX[-1], 0.), "invalid_price")):
            with self.subTest(reason=reason):
                self.assertEqual(self.one(edit), (None, reason, ""))

    def test_simulate_ticker_still_returns_none_for_gaps(self):  # research/competing_report.py relies on it
        self.assertIsNone(scan.simulate_ticker(("A", frame(A=lambda s: s.where(s.index < IDX[-3])), W)))

    def test_exception_is_named(self):
        with patch("scan.macro_events", side_effect=FileNotFoundError("macro_events.csv")):
            rows, reason, detail = self.one()
        self.assertEqual((rows, reason), (None, "error"))
        self.assertIn("FileNotFoundError: macro_events.csv", detail)

    def test_nan_paths_are_not_zero_chance(self):
        with patch("scan.simulate_ticker", return_value=(1., None, dict(high=None, close=np.full((5, 126), np.nan)))):
            self.assertEqual(self.one()[1], "error")


class Check(unittest.TestCase):
    ok, bad = ([[1]], None, ""), (None, "error", "KeyError: 'x'")

    def test_single_bad_ticker_is_kept_apart(self):
        coverage, problems = scan.check(["A", "B", "C"], [self.ok, self.bad, self.ok])
        self.assertEqual((coverage["requested"], coverage["ok"], coverage["error"]), (3, 2, 1))
        self.assertEqual(problems.values.tolist(), [["B", "error", "KeyError: 'x'"]])

    def test_common_fault_raises(self):
        names = [str(i) for i in range(100)]
        gone = (None, "missing", "")
        for fault in (self.bad, gone):
            scan.check(names, [self.ok] * 96 + [fault] * 4)
            with self.assertRaises(scan.SourceError):
                scan.check(names, [self.ok] * 95 + [fault] * 5)
        with self.assertRaises(scan.SourceError):
            scan.check(["A"], [self.bad])

    def test_new_listings_do_not_hide_a_common_fault(self):
        short = (None, "short", "")
        with self.assertRaises(scan.SourceError):
            scan.check([str(i) for i in range(200)], [short] * 140 + [self.ok] * 56 + [self.bad] * 4)


class InlinePool:
    """Runs in this process, so the patches below reach scan_ticker."""
    def __init__(self, *_): pass
    def __enter__(self): return self
    def __exit__(self, *_): pass
    def map(self, f, tasks, chunksize): return map(f, tasks)


class Run(unittest.TestCase):
    def run_main(self, target, px, **patches):
        ohlc = pd.concat({f: px if f != "Stock Splits" else px * 0 for f in ("Close", "Volume", "Stock Splits")}, axis=1)
        names = pd.DataFrame({"Symbol": ["A", "B", "GONE"]})
        with patch("scan.SCAN_FILE", target), patch("scan.nasdaq_list", return_value=names), \
                patch("scan.load_weights", return_value=W), patch("scan.yf_download", return_value=ohlc), \
                patch("strategy.dashboard.last_close", return_value=IDX[-1]), patch("scan.ProcessPoolExecutor", InlinePool), \
                patch("scan.live_scores", side_effect=RuntimeError("offline")), \
                patch("scan.macro_events", patches.get("macro_events", scan.macro_events)), patch("builtins.print"):
            scan.main()

    def test_output_and_common_faults(self):
        px = frame(A=None, B=lambda s: s.where(s.index < IDX[-3]))
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "scan.joblib"
            self.run_main(target, px)
            saved = joblib.load(target)
            self.assertEqual(set(saved["table"].ticker), {"A"})
            self.assertEqual(saved["tickers"], 1)
            self.assertEqual(dict(zip(saved["problems"].ticker, saved["problems"].reason)), {"B": "stale", "GONE": "missing"})
            before = target.read_bytes()

            def no_file(*_):
                raise FileNotFoundError("macro_events.csv")
            for px2, patches in ((px, dict(macro_events=no_file)), (px.drop(columns="^IRX"), {}),
                                 (px.assign(**{"^IRX": np.nan}), {})):
                with self.assertRaises(scan.SourceError):
                    self.run_main(target, px2, **patches)
                self.assertEqual(target.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
