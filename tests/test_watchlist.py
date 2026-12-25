"""Exercise the actual page logic without starting Streamlit or downloading prices."""
import ast
from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd

from strategy.selection import select_snapshot


class WatchlistTests(unittest.TestCase):
    def setUp(self):
        import json
        from entry_study import GAINS, STOPS
        # The watchlist only needs the grid, not a local research run.
        metrics = dict(strat_q=[.10, -.10], hit=.5, hit_2023=.5, result=0.,
                       miss_loss=-.1, days_median=3, days_mean=4, worst_month=.5, n=2)
        grid = {f"0.8|1000000|{g}|{t}": dict(signal=metrics, no_signal=metrics)
                for g in GAINS for t in STOPS}
        study = patch("entry_study.STUDY_FILE")
        fixture = study.start()
        self.addCleanup(study.stop)
        fixture.exists.return_value = True
        fixture.read_text.return_value = json.dumps(dict(grid=grid, stocks=2, period="fixture"))
        self.st = st = MagicMock()
        st.tabs.return_value = [MagicMock() for _ in range(3)]
        st.radio.side_effect = lambda name, opts, **kw: opts[kw.get("index", 0)]
        st.select_slider.side_effect = st.number_input.side_effect = lambda name, *args, **kw: kw["value"]
        st.slider.return_value = 25
        self.market = dict(vix=23.8, date="2026-01-05", fear=False)
        self.env = dict(st=st, pd=pd, np=np, replace=replace, select_snapshot=select_snapshot,
                        market_now=lambda: self.market, load_weights=lambda: {}, spac_set=set,
                        show_sample=MagicMock(), rescue_help=MagicMock(), fund_caption=MagicMock())
        tree = ast.parse((Path(__file__).parents[1] / "app.py").read_text(encoding="utf-8"))
        funcs = {"plus5", "selection_config", "display_selection", "show_exclusions"}
        tree.body = [n for n in tree.body if getattr(n, "name", "") in funcs or
                     (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("FILTERS", "FILTER_HELP", "STOP_NAMES"))]
        exec(compile(tree, "app.py", "exec"), self.env)
        self.scan = dict(closed_session=True, date=self.market["date"], lag=756, tickers=1, table=pd.DataFrame([
            dict(ticker="ABC", price=10, dv20=2e6, rv63=.9, fund=.9, mc=3e9, ret3y=-.1, h=126, g10=.8)]))

    def render(self):
        with patch.object(pd.DataFrame, "style"), patch("scan.SCAN_FILE") as path, patch("joblib.load", return_value=self.scan):
            path.exists.return_value = True
            self.env["plus5"]()
        self.env["rescue_help"].assert_called_once()
        self.env["fund_caption"].assert_called_once()
        self.st.table.assert_called_once()
        self.assertTrue(any("Kockázat:" in str(c) for c in self.st.caption.call_args_list))

    def test_no_signal(self):
        self.render()
        self.st.subheader.assert_any_call("Megfigyelésre, ma nem vétel")
        frame = self.st.dataframe.call_args.args[0]
        self.assertEqual(frame.Ticker.tolist(), ["?detail=ABC&amount=2000&gain=0.1&days=126"])
        self.assertIn("3 éves változás", frame)
        self.st.column_config.LinkColumn.assert_called_once()
        self.st.empty.return_value.success.assert_not_called()
        self.st.empty.return_value.warning.assert_called()
        self.assertNotIn("Vételi limitár", frame)

    def test_stale(self):
        self.scan["date"] = "2026-01-02"
        self.render()
        warning = self.st.warning.call_args.args[0]
        for text in ("2026-01-02", "2026-01-05", "Részvénykereső"):
            self.assertIn(text, warning)

    def test_empty(self):
        self.scan["table"]["fund"] = .1
        self.render()
        self.st.info.assert_any_call("Nincs a feltételeknek megfelelő részvény.")

    def test_signal(self):
        self.market.update(fear=True, vix=25.)
        self.env["similar_stocks"] = lambda *args: ([0.], [0.])
        self.render()
        self.st.empty.return_value.success.assert_called_once()
        self.assertIn("Vételi limitár", self.st.dataframe.call_args.args[0])

    def test_intraday_scan_never_signals(self):
        self.market.update(fear=True, vix=26.)
        self.scan.pop("closed_session")
        self.render()
        self.st.empty.return_value.success.assert_not_called()
        self.assertIn("Nem igazolt", self.st.warning.call_args.args[0])
        self.assertIn("A piac jelez", self.st.empty.return_value.warning.call_args.args[0])  # the VIX does signal, only the candidate is missing

    def test_no_vix(self):
        self.market.update(fear=False, vix=np.nan)
        with patch.object(pd.DataFrame, "style"), patch("scan.SCAN_FILE") as path:
            self.env["plus5"]()
            path.exists.assert_not_called()
        self.st.empty.return_value.success.assert_not_called()
        self.env["rescue_help"].assert_not_called()

