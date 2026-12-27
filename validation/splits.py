"""Time order of training, calibration and test, and which decision days may be evaluated (docs/metrics.md, section 5)."""
import numpy as np
import pandas as pd

HOLDOUT_START = pd.Timestamp("2026-12-18")  # every earlier day was seen while the strategy was developed; only #12 may open later ones


def complete_sessions(closes):
    """Days on which at least half as many stocks have a close as on the median day; drops a partly downloaded last day.
    closes: one column per stock, without indices such as ^VIX."""
    n = closes.notna().sum(axis=1)
    return closes.index[n >= n.median() / 2]


def last_mature_day(sessions, window=126):
    """Last decision day with a whole window after it: entry is the next session, which is day 1 of the window."""
    return sessions[-1 - window]


def episodes(days, gap=30):
    """Crisis number of each decision day: a new one starts after more than `gap` calendar days without a decision."""
    d = pd.DatetimeIndex(days)
    u = d.unique().sort_values()
    return np.cumsum(np.r_[True, np.diff(u) > np.timedelta64(gap, "D")])[u.searchsorted(d)]


def walk_forward(days, deadlines, first_year, calibration_years=2):
    """Yield (year, train, calibration, test) masks. A training or calibration case is kept only if its whole outcome
    window (deadline) ended before the next block starts, so no outcome overlaps a later block. Test cases whose window
    reaches HOLDOUT_START are left out for the same reason.
    Test windows do overlap each other: use episodes() for their uncertainty."""
    d, end = pd.DatetimeIndex(days), pd.DatetimeIndex(deadlines)
    if d.hasnans or end.hasnans or (end <= d).any():
        raise ValueError("Every case needs a deadline after its decision day")
    if (d >= HOLDOUT_START).any():
        raise ValueError("Holdout days must not be used for development")
    for year in range(first_year, d.year.max() + 1):
        test_start, cal_start = pd.Timestamp(year, 1, 1), pd.Timestamp(year - calibration_years, 1, 1)
        test = (d.year == year) & (end < HOLDOUT_START)
        if test.any():
            yield year, (d < cal_start) & (end < cal_start), (d >= cal_start) & (d < test_start) & (end < test_start), test


def non_overlapping(cases):
    """Mask of the cases left when a company is not bought again before its previous trade is over, so no two outcomes of one
    company share a session. Needs day, ticker and exit_day; the order of the rows does not matter."""
    keep, free = pd.Series(False, index=cases.index), {}
    for i, day, ticker, end in cases[["day", "ticker", "exit_day"]].sort_values(["day", "ticker"]).itertuples(name=None):
        if ticker not in free or day >= free[ticker]:  # bought at the next open, as in one_at_a_time()
            keep[i], free[ticker] = True, end
    return keep
