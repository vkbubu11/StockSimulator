"""Turning a score into a probability with earlier cases only, and judging it at several buying thresholds (#9)."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from validation.metrics import failure_summary, one_at_a_time


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def platt(score, reached, weight=None):
    """Probability as a function of a score in (0, 1), fitted on earlier cases. A score may never be turned upside down:
    with a non-positive slope, or only one kind of outcome, the plain (smoothed) frequency is returned for everybody."""
    x, y = logit(score).reshape(-1, 1), np.asarray(reached, int)
    w = np.ones(len(y)) if weight is None else np.asarray(weight, float)
    flat = float(((w * y).sum() + 1) / (w.sum() + 2))
    if len(set(y)) == 2:
        m = LogisticRegression(C=1.).fit(x, y, sample_weight=w)
        if m.coef_[0, 0] > 0:
            return lambda s: m.predict_proba(logit(s).reshape(-1, 1))[:, 1]
    return lambda s: np.full(len(np.atleast_1d(s)), flat)


def brier(p, reached):
    return float(np.mean((np.asarray(p, float) - np.asarray(reached, float)) ** 2))


def reliability(p, reached, edges=(0, .8, .85, .9, .95, 1.0001)):
    """Predicted and actual frequency by probability band."""
    d = pd.DataFrame({"p": np.asarray(p, float), "y": np.asarray(reached, float)})
    return d.groupby(pd.cut(d["p"], edges, right=False), observed=True).agg(n=("y", "size"), predicted=("p", "mean"), actual=("y", "mean"))


def day_picks(cases, p, threshold):
    """The one company to buy on each day: highest probability (ties: fundamental rank, then ticker), nothing below the threshold.
    threshold None = buying is not allowed. Pass every candidate of the day, also those whose outcome later proved unknown."""
    if threshold is None:
        return cases.iloc[:0].assign(p=0.)
    d = cases.assign(p=np.asarray(p, float))
    d = d[d["p"] >= threshold].sort_values(["day", "p", "rank", "ticker"], ascending=[True, False, False, True])
    return d.groupby("day").head(1)


def judge(picks, signal_days):
    """One row of the threshold table for day_picks(). signal_days = every day with a signal in the period, whatever happened later and
    also without any candidate; a pick on another day is an error. Picks whose outcome is unknown are only counted."""
    if not picks["day"].isin(signal_days).all():
        raise ValueError("Pick outside the evaluated signal days")
    out = {"coverage": picks["day"].nunique() / len(signal_days), "unknown": int((~picks["known"]).sum())}
    picks = picks[picks["known"]]
    if picks.empty:
        return out
    s, t = failure_summary(picks), one_at_a_time(picks.assign(rank=picks["p"]))
    return out | {"days": len(picks), "companies": s["companies"], "episodes": s["episodes"], "hit": 1 - s["rate"], "ci": [1 - s["ci"][1], 1 - s["ci"][0]],
                  "brier": brier(picks["p"], ~picks["failed"]), "net": float(picks["net"].mean()), "trades": len(t), "trades_failed": int(t["failed"].sum()),
                  "trade_net": float(t["net"].mean()), "worst_drop": float(t["held_drop"].min())}
