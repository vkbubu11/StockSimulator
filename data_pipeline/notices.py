"""Offline SEC EDGAR 25-NSE search import. Count filings, never assume liquidation."""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path

EXCHANGES = {
    "0000876661": "NYSE",
    "0001354457": "NASDAQ",
    "0001143313": "NYSE_AMERICAN",
    "0001143362": "NYSE_ARCA",
    "0001417835": "CBOE_BZX",
}


def read_pages(pages, start, end):
    """One search interval, all pages. A repeated accession must agree."""
    if start > end:
        raise ValueError("Reversed date range")
    expected = None
    rows = {}
    for page in pages:
        if page.get("timed_out", True) or page["_shards"]["failed"]:
            raise ValueError("Incomplete SEC response")
        hits = page["hits"]
        total = hits["total"]
        if total["relation"] != "eq" or expected not in (None, total["value"]):
            raise ValueError("Unstable or capped result count")
        expected = total["value"]
        for hit in hits["hits"]:
            s = hit["_source"]
            day = date.fromisoformat(s["file_date"])
            accession = s["adsh"]
            if not accession or s["form"] != "25-NSE" or not start <= day <= end:
                raise ValueError("Unexpected SEC filing")
            ciks = set(s["ciks"])
            exchanges = ciks.intersection(EXCHANGES)
            name = EXCHANGES[next(iter(exchanges))] if len(exchanges) == 1 else "OTHER_OR_UNKNOWN"
            issuers = sorted(ciks - exchanges) if len(exchanges) == 1 else []
            record = dict(filed=day.isoformat(), exchange=name, accession=accession,
                          issuer=issuers[0] if len(issuers) == 1 else None,
                          effective=None, payout=None)
            if rows.setdefault(accession, record) != record:
                raise ValueError("Conflicting filing")
    if len(rows) != expected:
        raise ValueError("Missing page or non-unique search results")
    return [rows[k] for k in sorted(rows)]


def summary(records):
    counts = Counter((r["filed"][:4], r["exchange"]) for r in records)
    return [dict(year=y, exchange=e, notices=n, unresolved_payouts=n)
            for (y, e), n in sorted(counts.items())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=date.fromisoformat)
    parser.add_argument("end", type=date.fromisoformat)
    parser.add_argument("output", type=Path)
    parser.add_argument("pages", type=Path, nargs="+")
    args = parser.parse_args()
    raw = [p.read_bytes() for p in args.pages]
    records = read_pages(map(json.loads, raw), args.start, args.end)
    report = dict(start=str(args.start), end=str(args.end), full_validation=False,
                  sha256=sorted(hashlib.sha256(b).hexdigest() for b in raw),
                  groups=summary(records), records=records)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, sort_keys=True)
    print(report["groups"])


if __name__ == "__main__":
    main()
