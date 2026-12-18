"""A #40 eseményadatai a SEC submissions adataiból, pontos befogadási idővel -> data/sec_events.parquet
A jelölt kör: a #33 tanítómintájának jeles napi, volatilis jelöltjei. Csak darabszámokat ír ki. Kb. 15 perc; a SEC_CONTACT változót kéri."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
from build_fundamentals import get
from build_insider_history import contact
from sim import HERE

D = HERE / "data"
FIELDS = ["form", "filingDate", "acceptanceDateTime", "items", "accessionNumber"]


def rows(ticker, cik, block):
    return pd.DataFrame({k: block.get(k, [""] * len(block["form"])) for k in FIELDS}).assign(ticker=ticker, cik=cik)


def main(training=D / "training-v1"):
    h = contact()
    x = pd.read_parquet(training / "features.parquet", columns=["ticker", "vix", "rv"])
    tickers = sorted(set(x.loc[(x["vix"] >= 24.5) & (x["rv"] >= .8), "ticker"].astype(str)))
    ciks = {v["ticker"].replace(".", "-"): int(v["cik_str"]) for v in get("https://www.sec.gov/files/company_tickers.json", h).values()}

    def one(t):
        if t not in ciks:
            return None
        j = get(f"https://data.sec.gov/submissions/CIK{ciks[t]:010d}.json", h)
        if not j:
            return None
        parts = [rows(t, ciks[t], j["filings"]["recent"])]
        for f in j["filings"].get("files", []):
            more = get("https://data.sec.gov/submissions/" + f["name"], h)
            if more:
                parts.append(rows(t, ciks[t], more))
        return pd.concat(parts, ignore_index=True)
    with ThreadPoolExecutor(6) as ex:
        found = [r for r in ex.map(one, tickers) if r is not None]
    e = pd.concat(found, ignore_index=True)
    e["accepted"] = pd.to_datetime(e["acceptanceDateTime"], utc=True, errors="coerce").dt.tz_convert("America/New_York").dt.tz_localize(None)
    e["filed"] = pd.to_datetime(e["filingDate"], errors="coerce")
    e = e.drop(columns=["acceptanceDateTime", "filingDate"]).dropna(subset=["filed"])
    e.to_parquet(D / "sec_events.parquet")
    print(f"{len(tickers)} jelölt ticker, ebből {len(found)} SEC-adattal; {len(e):,} beadás, pontos idővel: {e['accepted'].notna().mean():.1%}")


if __name__ == "__main__":
    main()
