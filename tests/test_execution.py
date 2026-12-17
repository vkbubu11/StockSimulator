import json
from pathlib import Path
import unittest

import pandas as pd

from strategy.config import StrategyConfig
from strategy.execution import evaluate_trade, net_return, target_multiple, trade_dates

MARKET = pd.bdate_range("2025-01-01", "2026-12-31")
SIGNAL = "2025-01-30"


class ExecutionTests(unittest.TestCase):
    def test_reference(self):
        path = Path(__file__).parent / "fixtures" / "metrics_examples.json"
        if not path.exists():
            self.skipTest("Requires #17 examples")
        examples = json.loads(path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(examples), 11)
        for case in examples:
            with self.subTest(case["name"]):
                result = evaluate_trade(case["bars"], SIGNAL, MARKET, case["market_end"])
                self.assertEqual(result["deadline"], pd.Timestamp(case["last_day"]))
                self.assertEqual({k: result[k] for k in case["expected"]}, case["expected"])

    def test_fees(self):
        self.assertAlmostEqual(net_return(.1, StrategyConfig()), .0901, 4)
        for amount in (100, 500, 1500, 2000, 10000):
            cfg = StrategyConfig(amount=amount)
            self.assertAlmostEqual(net_return(target_multiple(cfg) - 1, cfg), .1, 12)

    def test_calendar(self):
        self.assertEqual(trade_dates("2025-08-28", MARKET, StrategyConfig())[1],
                         pd.Timestamp("2026-02-27"))
        with self.assertRaises(ValueError):
            trade_dates(SIGNAL, MARKET[:40], StrategyConfig())

    def test_dual_hit_and_gap(self):
        bars = [["2025-01-31", 100, 101, 99, 100], ["2025-02-03", 105, 120, 79, 99]]
        result = evaluate_trade(bars, SIGNAL, MARKET, "2025-02-03")
        self.assertEqual(result["first"], ["ambiguous"] * 3)
        self.assertFalse(result["mature"])
        bars[1][1] = 115
        result = evaluate_trade(bars, SIGNAL, MARKET, "2025-07-31")
        self.assertEqual(result["first"], ["target_first"] * 3)
        self.assertAlmostEqual(result["held_drop"], -.01)
        self.assertAlmostEqual(result["net"], .10)

    def test_missing_and_slippage(self):
        cfg = StrategyConfig(horizon_unit="trading_days", horizon=3, slippage=.01,
                             target_basis="gross")
        bars = [["2025-01-31", 100, 101, 99, 100], ["2025-02-04", 100, 111.1, 99, 100]]
        result = evaluate_trade(bars, SIGNAL, MARKET, "2025-02-04", cfg)
        self.assertEqual(result["raw"], "expired")
        self.assertEqual(result["exit_price"], 99)
        self.assertEqual(result["entry_price"], 101)
        self.assertEqual(evaluate_trade(bars[1:], SIGNAL, MARKET, "2025-02-04", cfg)["raw"],
                         "missing_entry")
