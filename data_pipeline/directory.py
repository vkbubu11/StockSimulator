"""Audit one local pair of Nasdaq Trader directories without inferring membership."""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

HEADERS = {
    "nasdaqlisted": "Symbol|Security Name|Market Category|Test Issue|Financial Status|Round Lot Size|ETF|NextShares",
    "otherlisted": "ACT Symbol|Security Name|Exchange|CQS Symbol|ETF|Round Lot Size|Test Issue|NASDAQ Symbol",
}


def _issuers(raw):
    source = json.loads(raw)
    if source["fields"] != ["cik", "name", "ticker", "exchange"] or not source["data"]:
        raise ValueError("Unexpected SEC ticker file")
    issuers = defaultdict(set)
    for cik, _, ticker, _ in source["data"]:
        if (type(cik) is not int or not 0 < cik < 10**10
                or not isinstance(ticker, str) or not ticker.strip()):
            raise ValueError("Invalid SEC identity")
        issuers[ticker.strip().upper()].add(cik)
    return issuers


def audit(nasdaqlisted, otherlisted, *, sec=None):
    counts, seen, hashes = Counter(), set(), {}
    candidates = Counter()
    if sec is not None:
        hashes["sec"] = hashlib.sha256(sec).hexdigest()
        issuers = _issuers(sec)
    stamp = None
    for name, raw in (("nasdaqlisted", nasdaqlisted), ("otherlisted", otherlisted)):
        hashes[name] = hashlib.sha256(raw).hexdigest()
        lines = raw.decode("utf-8-sig").splitlines()
        if len(lines) < 3 or lines[0] != HEADERS[name]:
            raise ValueError(f"Empty or unexpected directory: {name}")
        footer = re.fullmatch(r"File Creation Time: (\d{10}:\d{2})\|+", lines[-1])
        if not footer:
            raise ValueError("Missing creation time")
        created = datetime.strptime(footer[1], "%m%d%Y%H:%M")
        if stamp is not None and stamp != created:
            raise ValueError("Different directory snapshots")
        stamp = created
        fields = lines[0].split("|")
        for line in lines[1:-1]:
            row = dict(zip(fields, line.split("|"), strict=True))
            symbol = row[fields[0]].strip().upper()
            venue = row.get("Exchange", "NASDAQ").strip()
            if not symbol or symbol in seen or not venue:
                raise ValueError("Missing or duplicate listing")
            seen.add(symbol)
            test, etf = row["Test Issue"], row["ETF"]
            if test not in ("Y", "N") or etf not in ("Y", "N"):
                raise ValueError("Unknown listing flag")
            group = "test" if test == "Y" else "etf" if etf == "Y" else "remaining"
            counts[venue, group] += 1
            if group == "remaining" and sec is not None:
                size = len(issuers.get(symbol, ()))
                category = "missing" if not size else "unique" if size == 1 else "ambiguous"
                candidates[venue, category] += 1
    groups = {venue: {key: counts[venue, key] for key in ("test", "etf", "remaining")}
              for venue in sorted({v for v, _ in counts})}
    report = dict(created=stamp.isoformat(), sha256=hashes, groups=groups,
                  rows=len(seen), full_validation=False)
    if sec is not None:
        report["issuer_candidates"] = {
            venue: {key: candidates[venue, key] for key in ("unique", "ambiguous", "missing")}
            for venue in groups
        }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sec", type=Path, help="Local SEC company_tickers_exchange.json")
    args = parser.parse_args()
    folder = args.folder
    print(json.dumps(audit((folder / "nasdaqlisted.txt").read_bytes(),
                           (folder / "otherlisted.txt").read_bytes(),
                           sec=args.sec.read_bytes() if args.sec else None), sort_keys=True))
