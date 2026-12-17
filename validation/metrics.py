"""Failure rates with honest uncertainty (docs/metrics.md, sections 6 and 7).
cases: one row per mature case with day, ticker, failed; one_at_a_time also needs rank and exit_day."""
import numpy as np

from selective import cp_upper
from validation.splits import episodes


def failure_summary(cases, reps=4000, seed=0):
    """Rate with a 95% interval from resampling whole episodes. Without any failed episode that interval collapses to 0-0,
    so upper_* give the one-sided 95% Clopper-Pearson bound on the share of companies / episodes with at least one failure."""
    if cases.empty:
        raise ValueError("No cases")
    ep = episodes(cases["day"])
    g = cases.assign(ep=ep).groupby("ep")["failed"].agg(["sum", "size"]).to_numpy(float)
    pick = np.random.default_rng(seed).integers(0, len(g), (reps, len(g)))
    total = g[pick].sum(axis=1)
    bad = cases[cases["failed"]]
    bad_ep, companies, bad_companies = int((g[:, 0] > 0).sum()), cases["ticker"].nunique(), bad["ticker"].nunique()
    return {"cases": len(cases), "companies": companies, "days": cases["day"].nunique(), "episodes": len(g),
            "rate": float(cases["failed"].mean()), "ci": np.quantile(total[:, 0] / total[:, 1], [.025, .975]).tolist(),
            "failed_companies": bad_companies, "upper_company": cp_upper(bad_companies, companies, .95),
            "failed_episodes": bad_ep, "upper_episode": cp_upper(bad_ep, len(g), .95)}


def rate_difference(cases, group, reps=4000, seed=0):
    """Failure rate of the group minus that of the rest, with a 95% interval; both sides are resampled in the same episodes."""
    group = np.asarray(group, bool)
    f = cases["failed"].to_numpy(bool)
    g = cases.assign(ep=episodes(cases["day"]), a=f & group, b=group, c=f & ~group, d=~group).groupby("ep")[list("abcd")].sum().to_numpy(float)
    t = g[np.random.default_rng(seed).integers(0, len(g), (reps, len(g)))].sum(axis=1)
    t = t[(t[:, 1] > 0) & (t[:, 3] > 0)]  # both groups must appear
    a, b, c, d = g.sum(axis=0)
    return float(a / b - c / d), np.quantile(t[:, 0] / t[:, 1] - t[:, 2] / t[:, 3], [.025, .975]).tolist()


def without_year(cases, year=2020):
    return cases[cases["day"].dt.year != year]


def one_at_a_time(cases):
    """The trades of a person holding one company: the first of the list (ties by ticker, as in strategy.selection) when the money is free, next decision on or after the exit day."""
    rows, free = [], None
    for day, g in cases.groupby("day"):
        if free is None or day >= free:
            best = g.sort_values(["rank", "ticker"], ascending=[False, True]).iloc[0]
            rows.append(best)
            free = best["exit_day"]
    return cases.iloc[:0] if not rows else type(cases)(rows).astype({"failed": bool})
