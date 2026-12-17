"""Build the signal audit and a separate 126-session compatibility export."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from data_pipeline.universe import FIELDS, cases, read_events, summary
from strategy.config import StrategyConfig


def build(folder, *, price_proxy=False):
    events = {} if price_proxy else read_events(folder / "membership.csv")
    vix = pd.read_parquet(folder / "macro.parquet")["^VIX"].sort_index()
    ranks = pd.read_parquet(folder / "fund_scores.parquet")
    scores = dict(tuple(ranks.groupby("ticker", observed=True)))
    cfg = StrategyConfig()
    pick = (vix >= cfg.min_vix) | (np.arange(len(vix)) % 5 == 0)
    parts = []
    symbols = set()
    for source, start, end in (("prices_9813", "1998-06-01", "2012-12-31"),
                               ("prices_all", "2013-01-01", vix.index.max())):
        prices = pd.read_parquet(folder / (source + ".parquet"))
        coverage = prices["Close"].notna().mean(axis=1)
        last = coverage[coverage > 0.5].last_valid_index()
        if last is None:
            raise ValueError(f"No majority close in {source}")
        calendar = pick.loc[prices.index.min():last]
        signals = calendar & (calendar.index >= start) & (calendar.index <= end)
        for ticker in prices["Close"].columns:
            if ticker.startswith("^") or ticker in ("SPY", "IWM"):
                continue
            symbols.add(ticker)
            bars = pd.DataFrame({field: prices[field, ticker] for field in FIELDS})
            rows = cases(ticker, bars, signals, events.get(ticker), scores.get(ticker),
                         tolerance=cfg.fill_tolerance)
            if not rows.empty:
                parts.append(rows)
    if not parts:
        raise ValueError("No candidate signals")
    audit = pd.concat(parts, ignore_index=True)
    audit["ticker"] = audit.ticker.astype("category")
    audit["vix"] = vix.reindex(audit.day).values
    audit["eligible"] = price_proxy | audit.membership.eq("member")
    selected = audit.loc[audit.eligible]
    complete = selected.loc[selected.e126.notna()]
    report = {
        "mode": "price_proxy" if price_proxy else "historical",
        "all_candidates": summary(audit),
        "eligible": summary(selected),
        "symbols_without_price_columns": sorted(set(events) - symbols),
        "complete_126": len(complete),
    }
    prefix = "proxy_" if price_proxy else ""
    audit.to_parquet(folder / (prefix + "universe_audit.parquet"), index=False)
    complete.to_parquet(folder / (prefix + "universe_cases.parquet"), index=False)
    text = json.dumps(report, indent=2)
    (folder / (prefix + "universe_report.json")).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--price-proxy", action="store_true")
    args = parser.parse_args()
    build(args.data, price_proxy=args.price_proxy)
