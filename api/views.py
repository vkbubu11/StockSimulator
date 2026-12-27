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
WARNINGS = {"partial": PARTIAL_WARNING, "unknown": "Az előszűrés lefedettsége nem igazolható."}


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


def answer(view, kind, state, source, data, *, strategy=FROZEN_ID, updated=None, valid_until=None, message=None, warning=None):
    return dict(version=1, view=view, kind=kind, state=state, strategy_id=strategy, source=source, updated=utc(updated),
                valid_until=utc(valid_until), message=message, warning=warning, data=data)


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
            found = records(self.log) if self.log.is_file() else None
            return found if found is None or all(isinstance(e, dict) and {"day", "kind"} <= set(e) for e in found) else None
        except (sqlite3.Error, OSError, ValueError):
            return None

    def day(self):
        return last_close(self.now(), self.session)


def scan_day(source, scan):
    """The session of a finished scan made with the frozen settings, or None when its metadata does not prove that."""
    try:
        day = pd.Timestamp(scan["date"])
        proven = scan["closed_session"] is True and scan["lag"] == 756 and day <= source.day() and source.session.is_on_offset(day) and not pd.isna(pd.Timestamp(scan["created"]))
    except (KeyError, TypeError, ValueError):
        return None
    return day if proven else None


def decision(source):
    day, events, scan, where = source.day(), source.events(), source.scan(), "paper.sqlite3 + scan_latest.joblib"
    if not events:
        return answer("decision", "paper", "missing", where, None, message="Nincs olvasható próbakereskedési napló.")
    v = decision_card(events, day, source.session, scan, now=source.now())
    fresh_buy = "explanation" in v
    if "action" not in v:  # nothing was logged for the last close
        return answer("decision", "paper", "stale", where, None, updated=last_record(events, v["latest"]), message=v["message"])
    # The coverage of another or an unverifiable scan says nothing about the list this decision was made from.
    proven = scan_day(source, scan) == day and v["scan"] == scan["date"] and v["scan_created"] == scan["created"]
    coverage = v["coverage_status"] if proven else "unknown"
    state = "stale" if v["action"] == "buy" and not fresh_buy else "fresh" if coverage == "eligible" else "partial"
    after = day + source.session
    data = dict(day=str(day.date()), action="buy" if fresh_buy else "none", ticker=v.get("ticker") if fresh_buy else None,
                entry=str(v["entry"]) if fresh_buy else None, deadline=str(v["deadline"]) if fresh_buy else None,
                indicative_target=number(v.get("reference")) if fresh_buy else None, coverage=coverage)
    # A purchase is only possible at the next open. Any other decision stands until the next close.
    return answer("decision", "paper", state, where, data, updated=v["recorded"], valid_until=at(after, 9, 30) if fresh_buy else at(after, 16),
                  message=v.get("explanation") or v.get("message"), warning=WARNINGS.get(coverage))


def last_record(events, day):
    return max((e["recorded_at"] for e in events if e["day"] == day and e.get("recorded_at")), default=None)


def candidates(source):
    """Companies that pass the frozen filters whatever the VIX is. signal_day tells whether the rule would buy at all."""
    day, scan, where = source.day(), source.scan(), "scan_latest.joblib"
    needed = ["ticker", "price", "rv63", "dv20", "fund", "mc", "ret3y"]
    try:
        scanned = scan_day(source, scan)
        if scanned is None:
            raise ValueError("Unverifiable scan")
        # scan.py writes the clock of this computer without a time zone
        updated = pd.Timestamp(scan["created"]).to_pydatetime().astimezone()
        names = pd.read_csv(source.names, keep_default_na=False)
        spacs = set(names.loc[names["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])
        picks, _ = select_snapshot(scan["table"].loc[scan["table"]["h"] == 126, needed], FROZEN.min_vix, spacs, FROZEN)
    except (KeyError, TypeError, ValueError, AttributeError, OSError):
        return answer("candidates", "scan", "missing", where, None, message="Nincs olvasható, igazolható előszűrés.")
    status = coverage_status(scan)[0]
    # Only a decision of the frozen rule made from this very scan tells its VIX.
    vix = next((e["vix"] for e in reversed(source.events() or []) if e["kind"] in ("decision", "attempt") and e.get("vix") is not None
                and e.get("model_id") == FROZEN_ID and e.get("holdout") and e["day"] == scan["date"] == e.get("scan_date") and e.get("scan_created") == scan["created"]), None)
    data = dict(day=str(scanned.date()), signal_day=None if vix is None else vix >= FROZEN.min_vix, coverage=status,
                items=[dict(ticker=r.ticker, close=number(r.price), rank=number(r.fund)) for r in picks.itertuples()])
    return answer("candidates", "scan", "stale" if scanned != day else "fresh" if status == "eligible" else "partial", where, data, updated=updated,
                  valid_until=at(scanned + source.session, 16), warning=WARNINGS.get(status),
                  message="Az előszűrés nem a legutóbbi lezárt napé. " * (scanned != day) + "A lista nem vételi jelzés.")


def portfolio(source):
    """The single position and the closed trades of the paper account. Never the user's real money.

    status: held = a later log row proves the purchase; planned = today's decision, before the open; unconfirmed = the open is over, no row proves it yet."""
    day, events, where = source.day(), source.events(), "paper.sqlite3"
    logged = sorted({e["day"] for e in events or [] if e["kind"] != "result" and e.get("model_id") == FROZEN_ID and e.get("holdout") and e["day"] <= str(day.date())})
    if not logged:
        return answer("portfolio", "paper", "missing", where, None, message="Nincs olvasható próbakereskedési napló.")
    last = pd.Timestamp(logged[-1])
    v, today = snapshot(events, last, source.session), decision(source) if last == day else None
    state, until, message, warning = "fresh" if today else "stale", at(day + source.session, 16), None if today else "A napló nem a legutóbbi lezárt napé.", None
    position = None
    if "ticker" in v:
        status = "held" if v["target"] is not None else "planned" if today and today["data"]["action"] == "buy" else "unconfirmed"
        if status == "planned":
            state, until, warning = today["state"], today["valid_until"], today["warning"]
        elif status == "unconfirmed":
            state, until, message = "stale", None, "A tervezett vételt még nem igazolja a napló."
        position = dict(status=status, ticker=v["ticker"], entry=str(v["entry"]), deadline=str(v["deadline"]), target=number(v["target"]))
        if status == "unconfirmed" and today and v["action"] == "buy" and source.now() < at(day + source.session, 9, 30):
            position, message = None, today["message"]  # hidden by the decision card before the open: its source is not verifiable
    data = dict(day=str(last.date()), position=position, closed=v["closed"], reached=v["hits"], unknown=v["unknown"])
    return answer("portfolio", "paper", state, where, data, updated=last_record(events, logged[-1]), valid_until=until, message=message, warning=warning)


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
    """Only the line the chosen widget shows, and the warning that must stand beside it."""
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
