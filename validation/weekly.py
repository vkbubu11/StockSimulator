"""Measure accepted long signals, including weeks without a signal.

sessions maps exchange sessions to coverage booleans. Naive dates are NY dates.
Each row represents one actionable decision, repeated notifications share its
signal date and ticker. Status is target, miss, pending, unknown, or unfilled.
net is the fractional return including both fees. Equity includes initial cash.
"""
from itertools import groupby
import numpy as np
import pandas as pd


def local_day(value):
    stamp = pd.Timestamp(value)
    if pd.isna(stamp):
        raise ValueError("Missing signal date")
    if stamp.tz is not None:
        stamp = stamp.tz_convert("America/New_York").tz_localize(None)
    return stamp.normalize()


def measure(rows, sessions, equity):
    calendar = {local_day(k): v for k, v in sessions.items()}
    if not calendar or len(calendar) != len(sessions) or any(type(v) is not bool for v in calendar.values()):
        raise ValueError("Expected distinct sessions and explicit coverage flags")
    frame = pd.DataFrame(rows, columns=["signal", "ticker", "status", "gross", "net"])
    frame["signal"] = pd.to_datetime(frame.signal.map(local_day))
    frame["ticker"] = frame.ticker.astype("string").str.upper().str.strip()
    if frame.ticker.fillna("").eq("").any() or not frame.signal.isin(calendar).all():
        raise ValueError("Invalid ticker or session")
    frame = frame.drop_duplicates()
    if frame.duplicated(["signal", "ticker"]).any():
        raise ValueError("Conflicting outcomes for one signal")
    if not frame.status.isin(["target", "miss", "pending", "unknown", "unfilled"]).all():
        raise ValueError("Invalid status")
    closed = frame[frame.status.isin(["target", "miss"])].copy()
    if not np.isfinite(closed[["gross","net"]].to_numpy(float)).all():
        raise ValueError("Missing return")
    if (closed.loc[closed.status=="target","gross"] < .10-1e-9).any():
        raise ValueError("Expected gross +10% target")
    nav = np.asarray(equity, dtype=float)
    if nav.ndim != 1 or not len(nav) or not np.isfinite(nav).all() or nav[0]<=0 or (nav<0).any():
        raise ValueError("Invalid equity")
    week = lambda series: series.dt.to_period("W-SUN")
    weeks = pd.DatetimeIndex(sorted(calendar)).to_period("W-SUN").unique()
    counts = frame.groupby(week(frame.signal)).size().reindex(weeks, fill_value=0)
    outcomes = closed.assign(hit=closed.status.eq("target")).groupby(week(closed.signal)).hit
    totals = outcomes.agg(["sum","size"]).reindex(weeks,fill_value=0).to_numpy(float)
    return dict(weeks=list(map(str,weeks)), counts=counts.tolist(), outcomes=totals.tolist(),
                missing=[str(k.date()) for k in sorted(calendar) if not calendar[k]],
                calendar=[str(k.date()) for k in sorted(calendar)],
                signals=len(frame), filled=int(frame.status.ne("unfilled").sum()),
                pending=int(frame.status.eq("pending").sum()), unknown=int(frame.status.eq("unknown").sum()),
                average=float(counts.mean()), ideal=float(counts.between(2,3).mean()),
                empty=int(counts.eq(0).sum()),
                gap=max((len(list(g)) for empty,g in groupby(counts.eq(0)) if empty),default=0),
                hit=float(closed.status.eq("target").mean()) if len(closed) else None,
                expected_net=float(closed.net.mean()) if len(closed) else None,
                severe=int((closed.gross < -.4-1e-9).sum()),
                drawdown=float((nav/np.maximum.accumulate(nav)-1).min()))


def compare(control, candidate, *, held_out, same_universe, seed=77):
    """Paired circular 26-week block bootstrap for overlapping six-month labels."""
    if control["calendar"] != candidate["calendar"] or not same_universe:
        raise ValueError("Compare the same universe and sessions")
    n = len(control["weeks"])
    interval = None
    if n >= 52:
        rng = np.random.default_rng(seed)
        start = rng.integers(n, size=(2000, (n+25)//26, 1))
        idx = ((start+np.arange(26))%n).reshape(2000,-1)[:,:n]
        def rates(report):
            hits, size = np.asarray(report["outcomes"])[idx].sum(axis=1).T
            return np.divide(hits,size,out=np.full_like(hits,np.nan),where=size>0)
        diff = rates(candidate)-rates(control)
        if np.isfinite(diff).sum()>=1900:
            interval = np.nanquantile(diff,[.025,.975]).tolist()
    complete = all(not (x["pending"] or x["unknown"] or x["missing"]) and x["hit"] is not None
                   for x in (control,candidate))
    improved = bool(held_out and complete and interval and interval[0]>0
                    and candidate["hit"]>control["hit"] and 2<=candidate["average"]<=3
                    and candidate["ideal"]>=control["ideal"]
                    and candidate["expected_net"]>=control["expected_net"])
    return dict(improved=improved, complete=complete, hit_delta_ci95=interval)
