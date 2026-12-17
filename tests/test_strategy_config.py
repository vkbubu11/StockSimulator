import csv
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from strategy.config import StrategyConfig

FIXTURES = Path(__file__).parent / "fixtures"


class ConfigTests(unittest.TestCase):
    def test_round_trip_with_signal_and_next_open(self):
        with (FIXTURES / "ohlcv.csv").open(newline="") as src:
            signal, entry, _ = csv.DictReader(src)
        cfg = StrategyConfig.load(FIXTURES / "net_6m.json")
        self.assertEqual(cfg, StrategyConfig())

        def decision_key(config):
            return (config.strategy_id, signal["ticker"], signal["date"],
                    float(signal[config.signal_time]), float(entry[config.entry.removeprefix("next_")]))

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "strategy.json"
            cfg.save(path)
            restored = StrategyConfig.load(path)
        self.assertEqual(decision_key(cfg), decision_key(restored))
        self.assertEqual(decision_key(restored)[-2:], (100, 102))

    def test_distinct_strategies(self):
        cfg = StrategyConfig()
        variants = [cfg, replace(cfg, require_not_above_3y=False), replace(cfg, max_positions=2), replace(cfg, target_basis="gross"),
                    replace(cfg, horizon_unit="trading_days", horizon=126),
                    replace(cfg, minimum_fee=0), replace(cfg, top_n=5)]
        self.assertEqual(len({c.strategy_id for c in variants}), len(variants))

    def test_numeric_normalization(self):
        self.assertEqual(StrategyConfig(minimum_fee=7).strategy_id, StrategyConfig().strategy_id)

    def test_invalid_inputs(self):
        for key, value in [("max_positions", 0), ("require_not_above_3y", 1), ("version", 2), ("horizon", True), ("target_gain", 0),
                           ("fee_rate", 1), ("amount", -1), ("min_price", float("nan")),
                           ("min_fund_rank", 1.1), ("target_basis", "unknown")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                StrategyConfig(**{key: value})

    def test_strict_schema(self):
        data = json.loads(StrategyConfig().to_json())
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "strategy.json"
            for invalid in ({}, dict(data, typo=1)):
                path.write_text(json.dumps(invalid))
                with self.assertRaises(ValueError):
                    StrategyConfig.load(path)
