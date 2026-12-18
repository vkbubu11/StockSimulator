"""Prospective second-stage sample. No access to prices or model fitting."""
import hashlib
import re

import pandas as pd

from validation.metrics import failure_summary


def freeze(model_sha, committed_at):
    """Bind the final model commit to its complete decision calendar."""
    from sim import TRADING_DAY

    stamp = pd.Timestamp(committed_at)
    if stamp.tz is None or not re.fullmatch("[0-9a-f]{40}", model_sha):
        raise ValueError("Expected timezone and full commit SHA")
    day = stamp.tz_convert("America/New_York").tz_localize(None).normalize()
    start = max(day, pd.Timestamp("2026-12-31")) + TRADING_DAY
    stop = start + pd.DateOffset(years=3)
    days = pd.date_range(start, stop, freq=TRADING_DAY, inclusive="left")
    payload = "|".join([model_sha, stamp.isoformat(), str(stop.date()), *days.strftime("%Y-%m-%d")])
    return days, stop, hashlib.sha256(payload.encode()).hexdigest()


def check_cutoff(last_used, start):
    """Include label maturity, calibration and model selection in last_used."""
    cutoff = pd.Timestamp(last_used)
    if pd.isna(cutoff) or cutoff >= start:
        raise ValueError("Missing or overlapping development cutoff")


def evaluate(cases, sessions, *, last_used, as_of, model_sha, committed_at, fingerprint):
    """One row per executed recommendation. Supply all eligible exchange sessions."""
    expected, stop, digest = freeze(model_sha, committed_at)
    if digest != fingerprint:
        raise ValueError("Changed prospective plan")
    check_cutoff(last_used, expected[0])
    now = pd.Timestamp(as_of)
    if pd.isna(now) or now < stop + pd.DateOffset(months=6):
        raise ValueError("Follow-up incomplete")
    days = pd.DatetimeIndex(sessions)
    if not days.equals(expected):
        raise ValueError("Invalid prospective calendar")
    trades = cases.copy()
    trades["day"] = pd.to_datetime(trades["day"])
    if (not trades.day.isin(days).all() or trades.day.duplicated().any()
            or not trades.status.isin(["target", "expired", "unknown"]).all()
            or trades.ticker.fillna("").str.strip().eq("").any()):
        raise ValueError("Invalid prospective purchases")
    report = dict(sessions=len(days), purchases=len(trades), frequency=len(trades) / len(days),
                  unknown=int(trades.status.eq("unknown").sum()))
    for name, failures in (("worst", ["expired", "unknown"]), ("best", ["expired"])):
        report[name] = (failure_summary(trades.assign(failed=trades.status.isin(failures)))
                        if len(trades) else None)
    return report
