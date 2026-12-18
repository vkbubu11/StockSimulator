"""Monthly comparison of the paper log (#13) with the fixed historical reference (#14). Run: python -m validation.monitor

Read-only: it never writes the log and never changes the rule or the model. An alert asks a person to look, nothing more.
Thresholds, fixed before the log has any independent trade (2026-12-18):
- too little data: fewer than MIN_TRADES closed trades; no verdict on accuracy.
- worse than history: the closed trades fail more often than the reference allows, one-sided binomial p < ALPHA.
- missed recommendations: on free signal days a purchase was missed for operational reasons (late run, only an attempt) more often than
  MAX_MISSED, or candidates were rarer than the reference allows (one-sided binomial p < ALPHA).
"""
import pandas as pd
from scipy.stats import binom

REFERENCE = {  # the frozen rule (#12, reports/validation.md)
    "trade_hit": 12 / 14,  # one company at a time on unseen NYSE companies, the only independent figure
    "trade_net": .044,  # average net result of those trades
    "candidate_days": 238 / 430,  # signal days with a candidate in the NASDAQ rehearsal of the same code
}
MIN_TRADES, ALPHA, MAX_MISSED = 10, .05, .2
FAILED = {"expired", "unknown"}


def frames(events, holdout_only=True):
    """Decisions (with the days that have only an attempt) and results, as tables."""
    e = pd.DataFrame(events)
    if e.empty:
        return pd.DataFrame(columns=["day", "kind", "action", "reason", "vix"]), pd.DataFrame(columns=["day", "status", "exit_day", "net"])
    e["day"] = pd.to_datetime(e["day"])
    if holdout_only:
        e = e[e.get("holdout", False).fillna(False).astype(bool)]
    d = e[e["kind"] == "decision"]
    tried = e[(e["kind"] == "attempt") & ~e["day"].isin(d["day"])].assign(action="skip", reason="attempt_only")
    r = e[e["kind"] == "result"].copy()
    if len(r):  # an unknown result has no exit day: it is closed on the day it was recorded
        r["exit_day"] = pd.to_datetime(r["exit_day"]).fillna(pd.to_datetime(r["recorded_day"]))
    else:
        r = pd.DataFrame(columns=["day", "status", "exit_day", "net"])
    return pd.concat([d, tried], ignore_index=True).sort_values("day"), r


def monthly(events, holdout_only=True):
    """One row per month. Decisions by decision day; closed trades by exit day; open = bought but not settled at the end of the month."""
    d, r = frames(events, holdout_only)
    if d.empty and r.empty:
        return pd.DataFrame()
    months = pd.period_range(min(d["day"].min(), r["exit_day"].min()) if len(r) else d["day"].min(),
                             max(d["day"].max(), r["exit_day"].max()) if len(r) else d["day"].max(), freq="M")
    buys = d[d["action"] == "buy"]
    rows = []
    for m in months:
        x, y = d[d["day"].dt.to_period("M") == m], r[r["exit_day"].dt.to_period("M") == m]
        end = m.end_time.normalize()
        settled = set(r.loc[r["exit_day"] <= end, "day"])
        rows.append({"month": str(m), "decisions": len(x), "signal_days": int((x["vix"] >= 24.5).sum()) if "vix" in x else 0,
                     "buys": int((x["action"] == "buy").sum()), **{k: int((x["reason"] == k).sum()) for k in ("no_candidate", "holding", "late", "attempt_only")},
                     "closed": len(y), "target": int((y["status"] == "target").sum()), "expired": int((y["status"] == "expired").sum()),
                     "unknown": int((y["status"] == "unknown").sum()), "net": y["net"].astype(float).mean() if len(y) else float("nan"),
                     "open": int(((buys["day"] <= end) & ~buys["day"].isin(settled)).sum())})
    return pd.DataFrame(rows)


def alerts(events, holdout_only=True, reference=REFERENCE):
    """The status of the log against the reference; every alert has a reason and a number."""
    d, r = frames(events, holdout_only)
    n, k = len(r), int(r["status"].isin(FAILED).sum())
    out = {"closed": n, "failed": k, "unknown": int((r["status"] == "unknown").sum()), "open": int((d["action"] == "buy").sum()) - n, "alerts": []}
    worse = binom.sf(k - 1, n, 1 - reference["trade_hit"]) if n else 1.  # P(at least k failures) if the reference held
    out["p_worse"] = float(worse)
    if worse < ALPHA:
        out["alerts"].append(f"worse_than_history: {k} / {n} failed, p = {worse:.3f}")
    free = d[(d["vix"] >= 24.5) & d["reason"].isin({"first_ranked", "no_candidate", "late", "attempt_only"})] if len(d) else d
    missed = int(free["reason"].isin({"late", "attempt_only"}).sum()) if len(free) else 0
    judged = free[free["reason"].isin({"first_ranked", "no_candidate"})] if len(free) else free
    out |= {"free_signal_days": len(free), "missed": missed, "candidate_days": int((judged["reason"] == "first_ranked").sum()) if len(judged) else 0}
    if len(free) and missed / len(free) > MAX_MISSED:
        out["alerts"].append(f"missed_recommendations: {missed} / {len(free)} free signal days without a run in time")
    rare = binom.cdf(out["candidate_days"], len(judged), reference["candidate_days"]) if len(judged) else 1.
    out["p_rare"] = float(rare)
    if rare < ALPHA:
        out["alerts"].append(f"few_candidates: {out['candidate_days']} / {len(judged)} free signal days had one, p = {rare:.3f}")
    out["status"] = "alert" if out["alerts"] else "too_little_data" if n < MIN_TRADES else "ok"
    return out


def main(path=None):
    import sys
    from paper.runner import LOG, records
    sys.stdout.reconfigure(encoding="utf-8")
    path = path or LOG
    if not path.exists():
        print("Még nincs napló: python scan.py, majd python -m paper.runner.")
        return
    events = records(path)
    a, table = alerts(events), monthly(events)
    say = {"ok": "rendben", "too_little_data": "kevés adat, még nincs ítélet", "alert": "RIASZTÁS"}
    print(f"Állapot: {say[a['status']]}. Lezárt ügylet {a['closed']} (sikertelen {a['failed']}, ebből ismeretlen {a['unknown']}), nyitott {a['open']}. "
          f"Referencia: {REFERENCE['trade_hit']:.0%} célba ért ügylet (NYSE).")
    for x in a["alerts"]:
        print("-", x)
    print(table.to_string(index=False) if len(table) else "Még nincs független (2026-12-18 utáni) döntés.")
    print("A figyelés semmit nem módosít; riasztásnál ember dönt a szabályról.")


if __name__ == "__main__":
    main()
