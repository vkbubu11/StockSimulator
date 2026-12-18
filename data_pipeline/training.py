"""Versioned research-only price proxy. Run python -m data_pipeline.training DATA OUTPUT."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from sim import TRADING_DAY
from strategy.config import StrategyConfig
from strategy.execution import target_multiple
from validation.splits import HOLDOUT_START, walk_forward

KEY = ["day", "ticker"]
FEATURES = ["rv", "dv", "dd", "rank", "vix"]
CFG = StrategyConfig()


def inputs(audit):
    x = audit.loc[audit.day < HOLDOUT_START, KEY + ["membership"] + FEATURES].copy()
    if audit.day.isna().any() or x.ticker.isna().any() or x.duplicated(KEY).any():
        raise ValueError("Missing or duplicate decision key")
    if x.membership.isna().any() or not x.membership.eq("unknown").all():
        raise ValueError("Only the price proxy is supported")
    return x.sort_values(KEY).reset_index(drop=True)


def outcomes(days, bars, calendar, as_of):
    """Vectorized #5 for the fixed net target. A gap before settlement censors the label."""
    if not bars.index.equals(calendar) or not calendar.is_unique or not calendar.is_monotonic_increasing:
        raise ValueError("Bars must align with ordered exchange sessions")
    i = calendar.get_indexer(days) + 1
    if (i == 0).any() or (i >= len(calendar)).any() or (days > as_of).any():
        raise ValueError("Invalid decision date")
    limits = calendar[i] + pd.DateOffset(months=CFG.horizon)
    if limits.max() > calendar[-1]:
        raise ValueError("Calendar too short")
    last = calendar.searchsorted(limits, side="right") - 1
    pos = i[:, None] + np.arange((last - i).max() + 1)
    active = (pos <= last[:, None]) & (pos < calendar.searchsorted(as_of, side="right"))
    o, h, l, c = bars[["Open", "High", "Low", "Close"]].to_numpy(float).T
    valid = (np.isfinite(o + h + l + c) & (l > 0) & (l <= np.minimum(o, c))
             & (h >= np.maximum(o, c)))
    valid[1:] &= ~(c[1:] > 10 * c[:-1])
    pos = pos.clip(max=len(calendar) - 1)
    entry = o[i, None] * (1 + CFG.slippage)
    fill = entry * target_multiple(CFG) * (1 + CFG.fill_tolerance)
    loss = entry * .8

    def first(mask):
        return np.where(active & mask, pos, len(calendar)).min(axis=1)

    bad = first(~valid[pos])
    hit = first(h[pos] >= fill * (1 - 1e-12))
    drop = first(l[pos] <= loss / (1 - 1e-12))
    mature = calendar[last] <= as_of
    known = mature & (bad > np.minimum(hit, last))
    target = hit <= last
    opening = o[hit.clip(max=len(calendar) - 1)]
    tie = target & (drop == hit)
    ambiguous = tie & (opening < fill[:, 0] * (1 - 1e-12)) & (opening > loss[:, 0] / (1 - 1e-12))
    lost = (drop < hit) | (tie & (opening <= loss[:, 0] / (1 - 1e-12)))

    def label(values, mask):
        return pd.array(np.where(mask, values.astype(float), np.nan), dtype="Int8")

    return pd.DataFrame(dict(deadline=calendar[last], known=known,
                             status=np.select([~mature, ~known, target],
                                              ["pending", "unknown", "target"], default="expired"),
                             target=label(target, known), expired=label(~target, known),
                             loss20=label(lost, known & ~ambiguous), ambiguous=known & ambiguous))


def splits(labels, first_year):
    for year, train, cal, test in walk_forward(labels.day, labels.deadline, first_year):
        known = labels.known.to_numpy(bool)
        yield year, train & known, cal & known, test & known


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(data, output):
    paths = [data / (name + ".parquet") for name in
             ("proxy_universe_audit", "prices_9813", "prices_all")]
    sources = {p.name: digest(p) for p in paths}
    x = inputs(pd.read_parquet(paths[0], columns=KEY + ["membership"] + FEATURES))
    parts = []
    for path, mask in zip(paths[1:], (x.day.dt.year < 2013, x.day.dt.year >= 2013)):
        prices = pd.read_parquet(path)
        prices = prices.loc[prices.index < HOLDOUT_START]
        end = prices.index.max()
        cal = pd.date_range(prices.index.min(), end + pd.DateOffset(months=7), freq=TRADING_DAY)
        for ticker, group in x[mask].groupby("ticker", observed=True):
            bars = prices.xs(ticker, axis=1, level=1).reindex(cal)
            y = outcomes(pd.DatetimeIndex(group.day), bars, cal, end)
            y.index = group.index
            parts.append(y)
    labels = x[KEY + ["membership"]].join(pd.concat(parts), validate="one_to_one")
    if labels.known.isna().any():
        raise ValueError("Unlabelled rows")
    output.mkdir(parents=True, exist_ok=False)
    manifest = dict(version=1, membership="unknown", full_validation=False,
                    sources=sources, config=json.loads(CFG.to_json()), rows=len(x), files={})
    for name, table in (("features", x), ("labels", labels)):
        path = output / (name + ".parquet")
        table.to_parquet(path, index=False)
        manifest["files"][name] = dict(sha256=digest(path), schema=table.dtypes.astype(str).to_dict())
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True))
    print(labels.status.value_counts())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.data, args.output)
