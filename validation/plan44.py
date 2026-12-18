"""Verify the archived #44 calendar and evaluate only completed paper decisions."""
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


def assess(events, as_of):
    """One decision per session. Join results by decision day, including post-window exits."""
    days, stop = calendar()
    expected = set(days.strftime("%Y-%m-%d"))
    decisions, results = {}, {}
    for event in events:
        day = event["day"]
        if not str(days[0].date()) <= day < str(stop.date()) or event["kind"] == "attempt":
            continue
        if day not in expected or event["model_id"] != FROZEN_ID or not event["holdout"]:
            raise ValueError("Unexpected session or strategy")
        dest = {"decision": decisions, "result": results}[event["kind"]]
        if day in dest:
            raise ValueError("Duplicate event")
        dest[day] = event
    if decisions.keys() != expected or any(d["action"] not in ("buy", "skip") for d in decisions.values()):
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
