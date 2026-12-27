"""Version 1 answers for the phone. Reads local files only: no download, no order, no write. Contract: api/README.md."""
import json
import math
import sqlite3
from functools import lru_cache
from pathlib import Path

import pandas as pd

from paper.dashboard import decision_card, snapshot
from paper.runner import DATA, LOG, records
from paper.scan_coverage import PARTIAL_WARNING, coverage_status
from strategy.dashboard import last_close
from strategy.selection import select_snapshot
from validation.holdout import FROZEN, FROZEN_ID

ARCHIVE = Path(__file__).resolve().parents[1] / "ios" / "History.json"
STRATEGIES, PERIODS = ("adaptive30", "base", "adaptive", "fixed30"), ("main", "early")
AREAS = ("results", "simulation", "calculator", "search", "targets", "backtest", "decision")
NEW_YORK = "America/New_York"


class BadRequest(ValueError):
    pass


def utc(value):
    if value is None:
        return None
    stamp = pd.Timestamp(value)
    return (stamp.tz_localize("UTC") if stamp.tz is None else stamp.tz_convert("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")


def at(day, hour, minute=0):
    return (day + pd.Timedelta(hours=hour, minutes=minute)).tz_localize(NEW_YORK)


def number(value):
    return float(value) if value is not None and math.isfinite(value) else None


def answer(view, kind, state, source, data, *, strategy=FROZEN_ID, updated=None, valid_until=None, message=None):
    return dict(version=1, view=view, kind=kind, state=state, strategy_id=strategy, source=source, updated=utc(updated),
                valid_until=utc(valid_until), message=message, data=data)


class Source:
    """The local files of one computer. now is a function, so tests can fix the clock."""

    def __init__(self, session, log=LOG, scan=DATA / "scan_latest.joblib", names=DATA / "nasdaq.csv", now=lambda: pd.Timestamp.now(tz="UTC")):
        self.session, self.log, self.scan_path, self.names, self.now = session, Path(log), Path(scan), Path(names), now
        self._scan = lru_cache(1)(self._load)

    def _load(self, stamp):
        import joblib
        return joblib.load(self.scan_path)

    def scan(self):
        try:
            found = self._scan(self.scan_path.stat().st_mtime_ns)
        except Exception:  # missing, half written or damaged: the answer says the source is not verifiable
            return {}
        return found if isinstance(found, dict) else {}

    def events(self):
        """The log, or None when it is missing or unreadable."""
        try:
            return records(self.log) if self.log.is_file() else None
        except (sqlite3.Error, OSError, ValueError):
            return None

    def day(self):
        return last_close(self.now(), self.session)


def decision(source):
    day, events, where = source.day(), source.events(), "paper.sqlite3 + scan_latest.joblib"
    if not events:
        return answer("decision", "paper", "missing", where, None, message="Nincs olvasható próbakereskedési napló.")
    v = decision_card(events, day, source.session, source.scan(), now=source.now())
    fresh_buy = "explanation" in v
    if "action" not in v and "reason" not in v:  # nothing was logged for the last close
        return answer("decision", "paper", "stale", where, None, updated=last_record(events, v["latest"]), message=v["message"])
    state = "stale" if v["action"] == "buy" and not fresh_buy else "partial" if v["coverage_status"] == "partial" else "fresh"
    after = day + source.session
    data = dict(day=str(day.date()), action="buy" if fresh_buy else "none", ticker=v.get("ticker") if fresh_buy else None,
                entry=str(v["entry"]) if fresh_buy else None, deadline=str(v["deadline"]) if fresh_buy else None,
                indicative_target=number(v.get("reference")) if fresh_buy else None, coverage=v["coverage_status"])
    text = " ".join(x for x in (v.get("explanation") or v.get("message"), v["coverage_warning"]) if x)
    # A purchase is only possible at the next open. Any other decision stands until the next close.
    return answer("decision", "paper", state, where, data, updated=v["recorded"], valid_until=at(after, 9, 30) if fresh_buy else at(after, 16), message=text)


def last_record(events, day):
    return max((e["recorded_at"] for e in events if e["day"] == day and e.get("recorded_at")), default=None)


def candidates(source):
    """Companies that pass the frozen filters whatever the VIX is. signal_day tells whether the rule would buy at all."""
    day, scan, where = source.day(), source.scan(), "scan_latest.joblib"
    table, status = scan.get("table"), coverage_status(scan)[0]
    needed = ["ticker", "price", "rv63", "dv20", "fund", "mc", "ret3y"]
    if not isinstance(table, pd.DataFrame) or not {*needed, "h"}.issubset(table) or not source.names.is_file():
        return answer("candidates", "scan", "missing", where, None, message="Nincs olvasható előszűrés.")
    names = pd.read_csv(source.names, keep_default_na=False)
    spacs = set(names.loc[names["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])
    picks, _ = select_snapshot(table.loc[table["h"] == 126, needed], FROZEN.min_vix, spacs, FROZEN)
    logged = [e for e in source.events() or [] if e["day"] == scan.get("date") and e["kind"] in ("decision", "attempt") and e.get("vix") is not None]
    vix = logged[-1]["vix"] if logged else None
    scan_day = pd.Timestamp(scan["date"])
    stale = scan_day != day or not scan.get("closed_session")
    state = "stale" if stale else "fresh" if status == "eligible" else "partial"
    message = " ".join(["Az előszűrés nem a legutóbbi lezárt napé."] * stale + [PARTIAL_WARNING] * (status == "partial")
                       + ["Az előszűrés lefedettsége nem igazolható."] * (status == "unknown") + ["A lista nem vételi jelzés."])
    data = dict(day=str(scan_day.date()), signal_day=None if vix is None else vix >= FROZEN.min_vix, coverage=status,
                items=[dict(ticker=r.ticker, close=number(r.price), rank=number(r.fund)) for r in picks.itertuples()])
    created = scan.get("created")
    # scan.py writes the clock of this computer without a time zone
    updated = None if created is None else pd.Timestamp(created).to_pydatetime().astimezone()
    return answer("candidates", "scan", state, where, data, updated=updated, valid_until=at(scan_day + source.session, 16), message=message)


def portfolio(source):
    """The single position and the closed trades of the paper account. Never the user's real money."""
    day, events, where = source.day(), source.events(), "paper.sqlite3"
    logged = sorted({e["day"] for e in events or [] if e["kind"] != "result" and e.get("model_id") == FROZEN_ID and e.get("holdout") and e["day"] <= str(day.date())})
    if not logged:
        return answer("portfolio", "paper", "missing", where, None, message="Nincs olvasható próbakereskedési napló.")
    last = pd.Timestamp(logged[-1])
    # On the last close the card decides: a purchase it hides must not appear here either.
    v = decision_card(events, day, source.session, source.scan(), now=source.now()) if last == day else snapshot(events, last, source.session)
    position = dict(ticker=v["ticker"], entry=str(v["entry"]), deadline=str(v["deadline"]), target=number(v["target"]),
                    opened=v["entry"] <= day.date()) if "ticker" in v else None
    data = dict(day=str(last.date()), position=position, closed=v["closed"], reached=v["hits"], unknown=v["unknown"])
    return answer("portfolio", "paper", "fresh" if last == day else "stale", where, data, updated=last_record(events, logged[-1]), valid_until=at(day + source.session, 16),
                  message=None if last == day else "A napló nem a legutóbbi lezárt napé.")


@lru_cache(1)
def archive(path=ARCHIVE):
    return json.loads(path.read_text(encoding="utf-8"))


def simulation(source, strategy="adaptive30", period="main"):
    if strategy not in STRATEGIES or period not in PERIODS:
        raise BadRequest("Unknown strategy or period")
    run = archive()[f"{period}-{strategy}"]
    return answer("simulation", "history", "archived", "StockSimulator.html", run, strategy=strategy, updated=run["days"][-1]["date"],
                  message="Mentett múltbeli futás, nem aktuális ajánlás.")


def widget(source, area="results", strategy="adaptive30"):
    """Only the line the chosen widget shows."""
    if area not in AREAS or strategy not in STRATEGIES:
        raise BadRequest("Unknown area or strategy")
    if area == "decision":
        full = decision(source)
        data = full["data"] and dict(day=full["data"]["day"], action=full["data"]["action"], ticker=full["data"]["ticker"])
    elif area == "calculator":
        full, data = answer("widget", "none", "fresh", "none", None, strategy=None), None
    else:
        full = simulation(source, strategy)
        days = full["data"]["days"]
        data = dict(day=days[-1]["date"], equity=days[-1]["equity"], count=len(full["data"]["trades"]))
    return full | dict(view="widget", area=area, message=None, data=data)


VIEWS = {"decision": (decision, ()), "candidates": (candidates, ()), "portfolio": (portfolio, ()),
         "simulation": (simulation, ("strategy", "period")), "widget": (widget, ("area", "strategy"))}
