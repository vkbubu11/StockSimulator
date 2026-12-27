"""Read-only Streamlit view of the frozen paper account."""
import sqlite3
from math import isfinite

from paper.scan_coverage import PARTIAL_WARNING, coverage_status, show_coverage

import pandas as pd

from paper.runner import DATA, LOG, records
from strategy.dashboard import last_close
from strategy.execution import target_multiple, trade_dates
from validation.holdout import FROZEN, FROZEN_ID, lower_bound
from validation.monitor import MIN_TRADES

REASONS = {
    "missing_market": "Hiányzik a piaci adat.",
    "no_signal": "A VIX a belépési küszöb alatt maradt.",
    "no_candidate": "Egyetlen részvény sem felelt meg a szűrőknek.",
    "late": "A vételi időablak már lezárult.",
    "stale_scan": "Az előszűrés elavult vagy nem teljes.",
    "missing_registry": "Hiányzik a részvénylista.",
    "missing_scan_data": "Hiányoznak az előszűrés adatai.",
    "invalid_scan": "Hibás vagy ismétlődő részvényadat.",
    "holding": "A tőkét már leköti egy pozíció.",
    "price_gap": "Hiányos az árfolyam, a pozíció még nincs lezárva.",
}


def result_known(event, day):
    """Use settlement session, never the original signal day as outcome date."""
    recorded = event.get("recorded_day")
    if recorded:
        return pd.Timestamp(recorded).date() <= day.date()
    # Legacy rows without an auditable recording time are not counted.
    stamp = pd.Timestamp(event.get("recorded_at"))
    return stamp.tzinfo is not None and stamp.tz_convert("America/New_York").date() <= day.date()


def snapshot(events, day, session):
    current = [e for e in events if e.get("model_id") == FROZEN_ID and e.get("holdout") and e["day"] <= str(day.date())]
    decisions = {e["day"]: e for e in current if e["kind"] == "decision"}
    results = {e["day"]: e for e in current if e["kind"] == "result" and result_known(e, day)}
    buys = {k: e for k, e in decisions.items() if e["action"] == "buy"}
    settled = [results[k]["status"] for k in buys if k in results]
    n, hits = len(settled), settled.count("target")
    view = dict(closed=n, hits=hits, unknown=settled.count("unknown"),
                lower=lower_bound(hits, n) if n >= MIN_TRADES else None,
                latest=max((e["day"] for e in current if e["kind"] != "result"), default="–"))
    key = str(day.date())
    event = decisions.get(key) or next((e for e in reversed(current)
                                        if e["kind"] == "attempt" and e["day"] == key), None)
    if not event:
        return dict(view, message="Nincs friss döntés a lezárt kereskedési napra.")
    view.update(scan=event.get("scan_date") or "–", recorded=event.get("recorded_at", "–"),
                scan_created=event.get("scan_created"), action=event.get("action"),
                reason=event.get("reason"), snapshot_id=event.get("snapshot_id"),
                excluded=event.get("excluded", {}))
    if event.get("action") == "buy" and event.get("reason") == "first_ranked":
        if event.get("scan_date") != key or not event.get("snapshot_id"):
            return dict(view, message="A napi adatforrás nem igazolható. Nincs új vétel.")
        view["explanation"] = (
            f"A {key} napi lezárt szűrésben a VIX elérte a {FROZEN.min_vix:g} pontos küszöböt. "
            "A feltételeket teljesítő részvények közül ez állt az első helyen "
            "a fundamentális rangsorban. Holtversenynél a részvénykód döntött."
        )
    reason = REASONS.get(event.get("reason"), "Nincs értékelhető jelzés.")
    if event["kind"] == "attempt":
        return dict(view, message="Még nincs végleges döntés. " + reason)
    if event["action"] != "buy":
        view["message"] = "Nincs új vétel. " + reason
    position = buys.get(event.get("open_day", key))
    if position and position["day"] not in results:
        start = pd.Timestamp(position["day"])
        calendar = pd.date_range(start, start + pd.DateOffset(months=8), freq=session)
        entry, end = trade_dates(start, calendar, FROZEN)
        view.update(target=event.get("open_target"), ticker=position["ticker"], entry=entry.date(), deadline=end.date(),
                    reference=position["close"] * target_multiple(FROZEN))
    return view


EXCLUSIONS = {"price": "Ár", "volatility": "Volatilitás", "turnover": "Forgalom", "spac": "SPAC",
              "company": "Cégszűrő vagy hiányzó fundamentum", "missing_probability": "Hiányzó esély",
              "outside_top": "Rangsorhatár", "missing_vix": "Hiányzó VIX", "no_signal": "VIX küszöb",
              "missing_spac_registry": "Hiányzó SPAC-lista"}


def decision_card(events, day, session, scan, *, now=None):
    """Only show a new buy card from a demonstrable scan/decision pair.

    A scanner-accepted partial list is allowed with an explicit warning;
    unknown coverage or mismatched provenance is still rejected.

    Historical/holding records remain visible; this does not change any decision
    in the frozen paper ledger or the underlying strategy.
    """
    view = snapshot(events, day, session)
    status, _ = coverage_status(scan)
    view["coverage_status"] = status
    view["coverage_warning"] = PARTIAL_WARNING if status == "partial" else None
    if view.get("action") != "buy":
        return view
    key = str(day.date())
    source_ok = (isinstance(scan, dict) and scan.get("date") == key
                 and scan.get("closed_session") is True and scan.get("lag") == 756
                 and bool(view.get("scan_created")) and scan.get("created") == view["scan_created"]
                 and bool(view.get("snapshot_id")) and view.get("scan") == key)
    opening = (day + session + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York")
    expired = now is not None and pd.Timestamp(now).tz_convert("America/New_York") >= opening
    if not (source_ok and status in ("eligible", "partial") and view.get("reason") == "first_ranked"
            and view.get("ticker") and isfinite(view.get("reference", float("nan")))):
        for name in ("ticker", "entry", "deadline", "target", "reference", "explanation"):
            view.pop(name, None)
        refreshed = (isinstance(scan, dict) and scan.get("date") == key
                     and view.get("scan") == key and bool(view.get("scan_created"))
                     and bool(scan.get("created")) and scan["created"] != view["scan_created"])
        if refreshed:
            view["message"] = ("Az előszűrés a döntés óta frissült; a naplózott döntés a korábbi listán alapul. "
                               "Nincs megjeleníthető új vételi javaslat.")
        else:
            view["message"] = "A vételi próbajelzés forrása vagy lefedettsége nem igazolható. Nincs megjeleníthető új vételi javaslat."
    elif expired:
        view.pop("explanation", None)
        view["message"] = "A próbavétel nyitási időablaka lezárult. Nincs új vételi javaslat; a naplózott próba korábbi döntés."
    elif status == "partial":
        view["explanation"] = view["explanation"].replace(
            "A feltételeket teljesítő részvények közül",
            "A rendelkezésre álló listában a feltételeket teljesítő részvények közül")
    return view


def show(st, session, path=LOG, scan_path=DATA / "scan_latest.joblib"):
    st.header("Napi döntés · próbakereskedés")
    st.warning("A 90%-os találati arány nem igazolt. A szabály nem ad egyedi célár- vagy veszteségi valószínűséget.")
    now = pd.Timestamp.now(tz="UTC")
    day = last_close(now, session)
    try:
        import joblib
        try:
            scan = joblib.load(scan_path) if scan_path.is_file() else {}
        except Exception:
            scan = {}
        v = decision_card(records(path) if path.is_file() else [], day, session, scan, now=now)
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        st.error("A próbakereskedési napló nem olvasható. Nincs ellenőrizhető döntés.")
    else:
        st.caption(f"Utolsó lezárt nap {day.date()} · Legutóbbi naplózott nap {v['latest']}")
        if "scan" in v:
            st.caption(f"Előszűrés {v['scan']} · Naplózás {v['recorded']}")
        st.caption("Forrás: helyi próbakereskedési napló és NASDAQ előszűrés. Stratégia: " + FROZEN_ID[:12])
        show_coverage(st, scan)
        excluded = v.get("excluded")
        if isinstance(excluded, dict) and excluded:
            st.caption("Kizárási okok: " + " · ".join(f"{EXCLUSIONS.get(k, k)}: {n}" for k, n in sorted(excluded.items())))
        if "message" in v:
            st.info(v["message"])
        if "ticker" in v:
            st.subheader(("Új próbavétel · " if "explanation" in v else "Naplózott próbapozíció · ") + v["ticker"])
            if "explanation" in v:
                st.write(v["explanation"])
                st.caption(f"Érvényesség: {v['entry']} nyitásáig. A próbajelzés csak a következő tőzsdenap nyitására vonatkozik. "
                           "A tényleges nyitóár még nem ismert. Ez a nézet nem küld megbízást.")
            st.caption(f"Szimulált összeg {FROZEN.amount:g} USD · vételi és eladási díj "
                       f"egyenként {FROZEN.fee_rate:.2%}, legalább {FROZEN.minimum_fee:g} USD. "
                       "A célár elérése bizonytalan, veszteség is lehetséges.")
            a, b, c = st.columns(3)
            a.metric("Tervezett nyitás", str(v["entry"]))
            if v["target"] is not None:
                b.metric("Nettó +10% · célár", f"{v['target']:.2f} USD")
            else:
                b.metric("Indikatív célár · nettó +10%", f"{v['reference']:.2f} USD")
            c.metric("Lejárat", str(v["deadline"]))
            if v["target"] is None:
                st.caption(f"A becslés a jelzés napi záróárból indul. A tényleges célár a nyitóár {target_multiple(FROZEN):.6f}-szorosa, mindkét díjjal számolva.")
        n = v["closed"]
        st.write(f"Lezárt próbák száma {n} · Célárat elért {v['hits']} · Ismeretlen kimenet {v['unknown']}")
        if v["lower"] is None:
            st.info(f"Kevés lezárt próba. Legalább {MIN_TRADES} után jelenik meg az arány.")
        else:
            st.write(f"Találati arány {v['hits']/n:.1%} · Egyoldali 95%-os alsó határ {v['lower']:.1%}")
            st.caption("Az ismeretlen kimenet sikertelennek számít. A határ független ügyleteket feltételez.")
    st.subheader("Történelmi ellenőrzés · NYSE")
    st.write("Egyszerre egy pozícióval 14 ügyletből 12 érte el a nettó +10%-ot hat hónapon belül (85,7%). Az egyoldali 95%-os alsó határ 61,5%.")
    st.write("A 2 646 egymással átfedő jelölt 13,8%-ánál legalább 20%-os esés következett be a célár vagy a lejárat előtt.")
    st.caption("Forrás: reports/validation.md · A múltbeli gyakoriság nem egyedi előrejelzés.")


