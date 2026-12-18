"""One local, append-only paper account. Run with python -m paper.runner."""
import hashlib
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from strategy.config import StrategyConfig
from strategy.dashboard import last_close
from strategy.execution import evaluate_trade, trade_dates
from strategy.selection import select_snapshot
from validation.splits import HOLDOUT_START
from validation.holdout import FROZEN, FROZEN_ID

DATA = Path(__file__).resolve().parents[1] / "data"
LOG = DATA / "paper.sqlite3"
OHLC = ["Open", "High", "Low", "Close"]


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, ensure_ascii=False)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def records(path=LOG):
    """Read committed records in insertion order without creating a missing log."""
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return [json.loads(row[0]) for row in db.execute("SELECT payload FROM events ORDER BY rowid")]


def decision(day, scan, vix, spacs):
    valid = vix is not None and math.isfinite(vix) and vix > 0
    event = dict(kind="decision", day=str(day.date()), action="skip", model_id=FROZEN_ID,
                 config=json.loads(FROZEN.to_json()), vix=float(vix) if valid else None,
                 scan_date=scan.get("date"), scan_created=scan.get("created"))
    frame = scan.get("table")
    columns = ["ticker", "price", "rv63", "dv20", "fund", "mc", "ret3y", "h"]
    if not valid:
        event["reason"] = "missing_market"
    elif vix < FROZEN.min_vix:
        event["reason"] = "no_signal"
    elif scan.get("date") != event["day"] or not scan.get("closed_session") or scan.get("lag") != 756:
        event["reason"] = "stale_scan"
    elif spacs is None:
        event["reason"] = "missing_registry"
    elif not isinstance(frame, pd.DataFrame) or not set(columns).issubset(frame):
        event["reason"] = "missing_scan_data"
    else:
        rows = frame.loc[frame.h == 126, columns]
        event["snapshot_id"] = digest([rows.to_json(date_format="iso", orient="split", double_precision=15), sorted(spacs)])
        if rows.empty or rows.ticker.isna().any() or rows.ticker.duplicated().any():
            event["reason"] = "invalid_scan"
        else:
            picks, excluded = select_snapshot(rows, vix, spacs, FROZEN)
            event["excluded"] = excluded.value_counts().to_dict()
            if picks.empty:
                event["reason"] = "no_candidate"
            else:
                best = picks.iloc[0]
                event.update(action="buy", ticker=best.ticker, rank=float(best.fund),
                             close=float(best.price), reason="first_ranked")
    event["data_id"] = digest({k: event.get(k) for k in ("day", "vix", "scan_date", "scan_created", "snapshot_id")})
    return event


def settle(previous, day, prices, session):
    """Skip missing bars without inventing fills. Release unresolved positions at expiry."""
    start = pd.Timestamp(previous["day"])
    cfg = StrategyConfig(**previous["config"])
    calendar = pd.date_range(start, start + pd.DateOffset(months=8), freq=session)
    entry, end = trade_dates(start, calendar, cfg)
    expected = calendar[(calendar >= entry) & (calendar <= min(day, end))]
    frame = prices(previous["ticker"], entry, min(day, end)).reindex(index=expected, columns=OHLC)
    bars = []
    for date, op, high, low, close in frame.dropna().itertuples(name=None):
        if not all(math.isfinite(x) and x > 0 for x in (op, high, low, close)):
            continue
        if not low <= min(op, close) <= max(op, close) <= high:
            continue
        bars.append((date, op, high, low, close))
    result = evaluate_trade(bars, start, calendar, day, cfg)
    if result["exit_day"] is None:
        if day >= end:
            return dict(kind="result", day=previous["day"], recorded_day=str(day.date()),
                        ticker=previous["ticker"], model_id=previous["model_id"],
                        entry_day=None if result["entry_price"] is None else str(entry.date()),
                        exit_day=None, deadline=str(end.date()), status="unknown", net=None,
                        entry_price=result["entry_price"], exit_price=None, held_drop=None,
                        data_id=digest(frame.to_json(date_format="iso", double_precision=15))), None, None
        return None, "price_gap" if len(bars) < len(expected) else "holding", result["target_price"]
    exit_day = result["exit_day"]
    return dict(kind="result", day=previous["day"], recorded_day=str(day.date()),
                ticker=previous["ticker"], model_id=previous["model_id"], entry_day=str(entry.date()),
                exit_day=str(exit_day.date()), status=result["raw"], net=float(result["net"]),
                entry_price=float(result["entry_price"]), exit_price=float(result["exit_price"]),
                held_drop=float(result["held_drop"]), data_id=digest(frame.loc[:exit_day].to_json(date_format="iso", double_precision=15))), None, None


def clock():
    return pd.Timestamp.now(tz="UTC")


def run(path, day, scan, vix, spacs, prices, session, *, now=None):
    """Serialize concurrent runs. One immutable decision and at most one result per signal day."""
    day = pd.Timestamp(day).normalize()
    if not session.is_on_offset(day) or FROZEN.strategy_id != FROZEN_ID:
        raise ValueError("Invalid session or changed model")
    key = str(day.date())
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=60)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS events (
            day TEXT, kind TEXT, payload TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(day, kind))""")
        last = db.execute("SELECT max(day) FROM events WHERE kind IN ('decision','attempt')").fetchone()[0]
        if last and key < last:
            raise ValueError("Cannot backdate decisions")
        existing = {r[0] for r in db.execute("SELECT kind FROM events WHERE day=?", (key,))}
        if "decision" in existing:
            return []
        pending = db.execute("""SELECT d.payload FROM events d WHERE d.kind='decision'
            AND json_extract(d.payload,'$.action')='buy'
            AND NOT EXISTS (SELECT 1 FROM events r WHERE r.kind='result' AND r.day=d.day)""").fetchone()
        events = []
        current = decision(day, scan, vix, spacs)
        if pending:
            previous = json.loads(pending[0])
            result, reason, open_target = settle(previous, day, prices, session)
            if result:
                events.append(result)
            else:
                current = {k: v for k, v in current.items() if k not in ("ticker", "rank", "close")}
                current.update(action="skip", reason=reason, open_day=previous["day"], open_target=open_target)
        # Check after potentially slow downloads, while holding the writer lock.
        stamp = clock() if now is None else pd.Timestamp(now)
        local = stamp.tz_convert("America/New_York")
        opening = (day + session + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York")
        if day > last_close(stamp, session):
            raise ValueError("Session not closed")
        if local >= opening and "open_day" not in current:
            current = {k: v for k, v in current.items() if k not in ("ticker", "rank", "close")}
            current.update(action="skip", reason="late")
        elif current["reason"] in {"stale_scan", "missing_market", "missing_scan_data",
                                   "missing_registry", "invalid_scan"}:
            current["kind"] = "attempt"
        if current["kind"] not in existing:
            events.append(current)
        for event in events:
            event.update(recorded_at=stamp.tz_convert("UTC").isoformat(),
                         holdout=pd.Timestamp(event["day"]) >= HOLDOUT_START)
        db.executemany("INSERT INTO events(day,kind,payload) VALUES (?,?,?)",
                       [(e["day"], e["kind"], encode(e)) for e in events])
        return events


def main():
    import joblib
    from scan import SCAN_FILE
    from sim import TRADING_DAY, yf_download

    day = last_close(clock(), TRADING_DAY)
    if LOG.exists() and LOG.stat().st_size and any(
        e["kind"] == "decision" and e["day"] == str(day.date()) for e in records(LOG)
    ):
        print("[]")
        return
    scan = joblib.load(SCAN_FILE) if SCAN_FILE.exists() else {}
    names = DATA / "nasdaq.csv"
    spacs = None
    if names.exists():
        listing = pd.read_csv(names, keep_default_na=False)
        spacs = set(listing.loc[listing.Name.str.contains("Acquisition|Merger Corp", case=False), "Symbol"])
    market = yf_download(["SPY", "^VIX"], period="1mo")["Close"]
    vix = market.get("^VIX", pd.Series(dtype=float)).get(day) if "SPY" in market and pd.notna(market.SPY.get(day)) else None

    def prices(ticker, start, end):
        raw = yf_download([ticker], start=start, end=end + pd.Timedelta(days=1))
        return raw.xs(ticker, level=1, axis=1)

    print(encode(run(LOG, day, scan, vix, spacs, prices, TRADING_DAY)))


if __name__ == "__main__":
    main()
