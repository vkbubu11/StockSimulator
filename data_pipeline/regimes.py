"""Research-only market state by decision close. Run with DATA and training directory."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from validation.splits import walk_forward


def indicators(index, closes):
    if not index.index.is_monotonic_increasing or not index.index.is_unique:
        raise ValueError("Expected ordered sessions")
    prices = closes.reindex(index.index)
    prices = prices.where((prices > 0) & np.isfinite(prices))
    average = prices.rolling(50).mean()
    breadth = (prices > average).where(average.notna()).mean(axis=1)
    return pd.DataFrame(dict(trend=index.pct_change(63, fill_method=None),
                             volatility=index.pct_change(fill_method=None).rolling(21).std() * np.sqrt(252),
                             breadth=breadth))


def classify(values, training_days):
    train = values.reindex(pd.DatetimeIndex(training_days).unique()).dropna()
    if train.empty:
        raise ValueError("No training sessions")
    mid = train.median()
    stress = values.volatility > train.volatility.quantile(.75)
    broad = values.breadth >= mid.breadth
    rising = values.trend >= mid.trend
    return pd.Series(np.select([values.isna().any(axis=1), stress, rising & broad, ~rising & ~broad],
                               ["unknown", "stress", "strong", "weak"], default="mixed"),
                     index=values.index, name="regime")


def states(values, labels, first_year=2005):
    parts = []
    for _, train, _, test in walk_forward(labels.day, labels.deadline, first_year):
        state = classify(values, labels.day[train])
        parts.append(state.reindex(labels.day[test].unique()))
    return pd.concat(parts).fillna("unknown").sort_index()


def main(data, training):
    index = pd.read_parquet(data / "macro.parquet")["^GSPC"].dropna()
    parts = []
    for source, early in (("prices_9813", True), ("prices_all", False)):
        closes = pd.read_parquet(data / (source + ".parquet"))["Close"]
        closes = closes[[s for s in closes if not s.startswith("^") and s not in ("SPY", "IWM")]]
        values = indicators(index, closes)
        parts.append(values[(values.index.year < 2013) == early])
    labels = pd.read_parquet(training / "labels.parquet")
    values = pd.concat(parts)
    state = states(values, labels)
    rows = labels.join(state, on="day", how="inner")
    print(rows.groupby("regime").agg(rows=("day", "size"), known=("target", "count"),
                                    hit=("target", "mean"), loss_n=("loss20", "count"),
                                    loss_rate=("loss20", "mean")))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
