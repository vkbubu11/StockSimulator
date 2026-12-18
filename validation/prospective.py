"""Prospective second-stage sample. No access to prices or model fitting."""
import pandas as pd

from validation.metrics import failure_summary

START = pd.Timestamp("2027-01-01")
STOP = pd.Timestamp("2030-01-01")


def check_cutoff(last_used):
    """Include label maturity, calibration and model selection in last_used."""
    cutoff = pd.Timestamp(last_used)
    if pd.isna(cutoff) or cutoff >= START:
        raise ValueError("Missing or overlapping development cutoff")


def evaluate(cases, sessions, *, last_used, as_of):
    """One row per executed recommendation. Supply all eligible exchange sessions."""
    check_cutoff(last_used)
    now = pd.Timestamp(as_of)
    if pd.isna(now) or now < STOP + pd.DateOffset(months=6):
        raise ValueError("Follow-up incomplete")
    days = pd.DatetimeIndex(sessions)
    if (days.empty or days.hasnans or not days.is_unique or not days.is_monotonic_increasing
            or days.min() < START or days.max() >= STOP):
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
