"""Release-time macro features and paired development Brier scores."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from data_pipeline.training import FEATURES, KEY, splits


def vintages(days, releases):
    """Rows: period, known (first usable close), inflation (year-on-year percent)."""
    r = releases.copy()
    for key in ("period", "known"):
        r[key] = pd.to_datetime(r[key], errors="raise").astype("datetime64[ns]")
    if (r[["period", "known"]].isna().any().any() or (r.period > r.known).any()
            or r.duplicated(["period", "known"]).any() or not np.isfinite(r.inflation).all()):
        raise ValueError("Invalid release history")
    r = r.sort_values(["known", "period"])
    # A late revision of an older period must not replace a newer observation.
    latest = r[r.period == r.period.cummax()].drop_duplicates("known", keep="last")
    result = latest.set_index("known").reindex(days, method="ffill")
    age = days - result.period
    return result.inflation.where(age <= pd.Timedelta(days=100))


def macro(days, market, releases=None):
    rates = market[["^IRX", "^TNX"]].reindex(days)
    out = pd.DataFrame(dict(rate=rates["^IRX"], slope=rates["^TNX"] - rates["^IRX"]))
    out["inflation"] = np.nan if releases is None else vintages(days, releases)
    return out


def compare(rows, first_year=2016):
    totals = np.zeros(2)
    n = 0
    for _, train, _, test in splits(rows, first_year):
        if not test.any() or rows.loc[train, "target"].nunique() < 2:
            continue
        extra = [k for k in ("rate", "slope", "inflation") if rows.loc[train, k].notna().any()]
        for j, columns in enumerate((FEATURES, FEATURES + extra)):
            model = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                  LogisticRegression(max_iter=500))
            model.fit(rows.loc[train, columns], rows.loc[train, "target"].to_numpy(int))
            p = model.predict_proba(rows.loc[test, columns])[:, 1]
            totals[j] += np.square(p - rows.loc[test, "target"].to_numpy(int)).sum()
        n += test.sum()
    if not n:
        raise ValueError("No eligible test rows")
    return int(n), totals / n


def main(data, training, releases=None):
    x, y = [pd.read_parquet(training / (name + ".parquet")) for name in ("features", "labels")]
    rows = x.merge(y[KEY + ["known", "target", "deadline"]], on=KEY, validate="one_to_one")
    if len(rows) != len(x) or len(rows) != len(y):
        raise ValueError("Mismatched keys")
    days = pd.DatetimeIndex(rows.day.unique()).sort_values()
    values = macro(days, pd.read_parquet(data / "macro.parquet"),
                   pd.read_csv(releases) if releases else None)
    print("Coverage (decision days)", values.notna().mean())
    print("Cases, Brier (base, augmented)", compare(rows.join(values, on="day")))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
