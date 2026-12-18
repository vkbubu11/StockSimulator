"""Verify the archived #44 calendar and evaluate only completed paper decisions."""
from datetime import date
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


def assess(events, as_of):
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
    report["minimum_trades_met"] = len(cases) >= MIN_TRADES
    return report
