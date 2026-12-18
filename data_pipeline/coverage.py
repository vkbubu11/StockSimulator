"""Audit a daily reference panel ordered by session. Never infer membership from prices."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date
from pathlib import Path


def audit(rows):
    groups = defaultdict(lambda: dict(ids=set(), expected=0, observed=0,
                                      delisted=0, bankrupt=0, unknown_payout=0))
    last = None
    seen, symbols, retired = set(), set(), set()
    for row in rows:
        day = date.fromisoformat(row["date"])
        if last and day < last:
            raise ValueError("Unsorted reference")
        if day != last:
            seen.clear()
            symbols.clear()
            last = day
        key, ticker, exchange = (row[k].strip().upper() for k in ("id", "ticker", "exchange"))
        if not all((key, ticker, exchange)) or key in seen or key in retired or ticker in symbols:
            raise ValueError("Missing or ambiguous US listing identity")
        seen.add(key)
        symbols.add(ticker)
        g = groups[day.year, exchange]
        g["ids"].add(key)
        g["expected"] += 1
        if row["matched"] not in ("0", "1"):
            raise ValueError("Expected matched flag")
        g["observed"] += int(row["matched"])
        event = row["event"]
        if event in ("bankrupt", "delisted"):
            retired.add(key)
            g["delisted"] += 1
            g["bankrupt"] += event == "bankrupt"
            if row["payout"] not in ("known", "unknown", ""):
                raise ValueError("Invalid payout status")
            g["unknown_payout"] += row["payout"] != "known"
        elif event or row["payout"]:
            raise ValueError("Unexpected event or payout")
    report = []
    for (year, exchange), g in sorted(groups.items()):
        report.append(dict(year=year, exchange=exchange, securities=len(g.pop("ids")),
                           coverage=g["observed"] / g["expected"], **g))
    # A perfect match cannot establish completeness of the reference itself.
    return dict(full_validation=False, groups=report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256()
    with args.panel.open("rb") as stream:
        def lines():
            for line in stream:
                digest.update(line)
                yield line.decode("utf-8-sig")
        result = audit(csv.DictReader(lines()))
    print(json.dumps(dict(result, sha256=digest.hexdigest()), sort_keys=True))


if __name__ == "__main__":
    main()
