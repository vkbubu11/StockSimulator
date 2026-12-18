"""Verify the archived #44 calendar and evaluate only completed paper decisions."""
from datetime import date
from math import isclose, isfinite
from pathlib import Path

import pandas as pd

from validation.holdout import FROZEN_ID
from validation.prospective import check_cutoff, evaluate, freeze

MODEL = "537fbb17f9a8deaadcf2ea7c626eede02465183e"
STAMP = "2026-12-18T11:10:51+01:00"
LAST_USED = "2026-12-18"
DIGEST = "b8e3748f0aca3cb930d813ef67adfece5970186ed9449c5128eb0ab37d290bdd"
ARCHIVE = Path(__file__).with_name("sessions44.txt")
MIN_TRADES = 200


def calendar(path=ARCHIVE):
    days, stop, digest = freeze(MODEL, STAMP)
    check_cutoff(LAST_USED, days[0])
    if digest != DIGEST or path.read_text(encoding="ascii").splitlines() != list(days.strftime("%Y-%m-%d")):
        raise ValueError("Calendar differs from the archived #44 plan")
    return days, stop


def _index(events, days, stop):
    expected = set(days.strftime("%Y-%m-%d"))
    decisions, results, attempts = {}, {}, set()
    for event in events:
        day = event["day"]
        if not str(days[0].date()) <= day < str(stop.date()):
            continue
        if day not in expected or event["model_id"] != FROZEN_ID or event["holdout"] is not True:
            raise ValueError("Unexpected session or strategy")
        if event["kind"] == "attempt":
            attempts.add(day)
            continue
        dest = {"decision": decisions, "result": results}[event["kind"]]
        if day in dest:
            raise ValueError("Duplicate event")
        dest[day] = event
    if any(d["action"] not in ("buy", "skip") for d in decisions.values()):
        raise ValueError("Invalid decision")
    return expected, decisions, results, attempts


def coverage(events, through):
    """Audit a snapshot through the last closed session without scoring any outcomes."""
    cutoff = date.fromisoformat(through).isoformat()
    days, stop = calendar()
    if cutoff < str(days[0].date()):
        return dict(expected=0, finalized=0, missing=[], attempt_only=[], late=[])
    due = days[days.strftime("%Y-%m-%d") <= cutoff]
    snapshot = (e for e in events if e["day"] <= cutoff and e["kind"] != "result")
    expected, decisions, _, attempts = _index(snapshot, due, stop)
    gaps = expected - decisions.keys()
    return dict(expected=len(expected), finalized=len(decisions),
                missing=sorted(gaps - attempts), attempt_only=sorted(gaps & attempts),
                late=sorted(day for day, d in decisions.items() if d.get("reason") == "late"))


def _losses(results):
    """Summarize logged outcomes only. Daily lows cannot establish intraday order."""
    known, drops = [], []
    for r in results:
        net, drop = r.get("net"), r.get("held_drop")
        if r["status"] == "unknown":
            if net is not None or drop is not None:
                raise ValueError("Unexpected return or drop for unknown outcome")
            continue
        if (any(type(x) not in (int, float) or not isfinite(x) for x in (net, drop))
                or not -1 <= drop <= 0):
            raise ValueError("Invalid logged return or drop")
        if r["status"] == "target" and net < .10 and not isclose(net, .10, rel_tol=1e-12):
            raise ValueError("Target below required net return")
        known.append(net)
        drops.append(drop)
    losses = sum(x < 0 for x in known)
    total = len(results)
    missing = total - len(known)
    return dict(known=len(known), negative=losses, worst_net=min(known, default=None),
                negative_rate_min=losses / total if total else None,
                negative_rate_max=(losses + missing) / total if total else None,
                logged_drop20=sum(x <= -.20 or isclose(x, -.20, rel_tol=1e-12) for x in drops))


def _benchmark(results, spy, days, stop):
    """Compare paired trades with adjusted SPY from entry open to exit close."""
    if (not isinstance(spy.index, pd.DatetimeIndex) or spy.index.tz is not None
            or spy.index.hasnans or not spy.index.is_unique or not spy.columns.is_unique
            or not spy.index.equals(spy.index.normalize())):
        raise ValueError("Expected unique daily SPY prices")
    for field in ("Open", "Close"):
        if field not in spy or spy[field].dtype.kind not in "iuf":
            raise ValueError("Expected numeric SPY Open and Close")
    entries = dict(zip(days.strftime("%Y-%m-%d"), days[1:].append(pd.DatetimeIndex([stop]))))
    nets, returns = [], []
    for day, r in results.items():
        if r["status"] == "unknown":
            continue
        entry, exit_day = entries[day], pd.Timestamp(r["exit_day"])
        if r.get("entry_day") != str(entry.date()) or exit_day < entry:
            raise ValueError("Invalid paper entry date")
        opening = spy["Open"].get(entry)
        closing = spy["Close"].get(exit_day)
        if any(pd.isna(x) or not isfinite(x) or x <= 0 for x in (opening, closing)):
            raise ValueError("Missing or invalid SPY price")
        nets.append(r["net"])
        returns.append(float(closing) / float(opening) - 1)
    n = len(nets)
    return dict(paired=n, unknown=len(results) - n,
                mean_net=sum(nets) / n if n else None,
                mean_spy=sum(returns) / n if n else None,
                mean_excess=(sum(nets) - sum(returns)) / n if n else None)


def assess(events, as_of, *, spy=None):
    """One decision per session. Join results by decision day, including post-window exits."""
    days, stop = calendar()
    expected, decisions, results, _ = _index(events, days, stop)
    if decisions.keys() != expected:
        raise ValueError("Incomplete decision log")
    buys = {day: d["ticker"] for day, d in decisions.items() if d["action"] == "buy"}
    if buys != {day: r["ticker"] for day, r in results.items()}:
        raise ValueError("Unmatched paper trade")
    rows = []
    busy_until = None
    for day in sorted(buys):
        r = results[day]
        if busy_until and day < busy_until:
            raise ValueError("Overlapping positions")
        if r["status"] != "unknown" and not r.get("exit_day"):
            raise ValueError("Missing exit date")
        busy_until = r["recorded_day"]
        if not day < (r.get("exit_day") or busy_until) <= busy_until <= str(pd.Timestamp(as_of).date()):
            raise ValueError("Invalid settlement date")
        rows.append((day, buys[day], r["status"]))
    cases = pd.DataFrame(rows, columns=["day", "ticker", "status"])
    report = evaluate(cases, days, last_used=LAST_USED, as_of=as_of, model_sha=MODEL,
                      committed_at=STAMP, fingerprint=DIGEST)
    report["losses"] = _losses(results.values())
    if spy is not None:
        report["benchmark"] = _benchmark(results, spy, days, stop)
    report["minimum_trades_met"] = len(cases) >= MIN_TRADES
    return report
