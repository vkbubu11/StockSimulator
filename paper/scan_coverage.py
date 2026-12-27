"""Read-only interpretation of the #75 scanner metadata. No ranking or log writes."""
from collections.abc import Mapping
from numbers import Integral

PARTIAL_WARNING = "Hiányos lista; a rangsor nem teljes."

LABELS = {
    "missing": "Hiányzó árfolyam",
    "short": "Túl rövid idősor",
    "stale": "Elavult árfolyam",
    "invalid_price": "Érvénytelen ár",
    "error": "Számítási hiba",
}


def coverage_status(scan):
    counts = scan.get("coverage") if isinstance(scan, Mapping) else None
    keys = ("requested", "ok", *LABELS)
    if not isinstance(counts, Mapping) or any(
        not isinstance(counts.get(k), Integral) or isinstance(counts.get(k), bool) or counts[k] < 0
        for k in keys
    ):
        return "unknown", {}
    counts = {k: int(counts[k]) for k in keys}
    if not counts["requested"] or not counts["ok"] or counts["requested"] != counts["ok"] + sum(counts[k] for k in LABELS):
        return "unknown", {}
    if scan.get("tickers") != counts["ok"]:
        return "unknown", {}
    if any(counts[k] for k in LABELS if k != "short"):
        return "partial", counts
    # Short history is an explicit ineligibility criterion, not a source fault.
    return "eligible", counts


def show_coverage(st, scan):
    status, c = coverage_status(scan)
    if status == "unknown":
        st.warning("Az előszűrés lefedettsége nem igazolható. Frissítsd az előszűrést.")
        return status
    label = f"Előszűrés lefedettsége: {c['ok']}/{c['requested']} részvény számolható."
    if status == "partial":
        st.warning(label + " " + PARTIAL_WARNING)
    else:
        st.caption(label)
    details = " · ".join(f"{name}: {c[key]}" for key, name in LABELS.items() if c[key])
    if details:
        st.caption(details)
    return status
