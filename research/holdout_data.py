"""A végső próba adatai: A = NYSE-törzsrészvények, B = a névszűrő által tévesen kihagyott NASDAQ-cégek -> data/holdout_{A,B}_{prices,facts}.parquet
Csak darabszámokat ír ki, eredményt nem (docs/holdout_protocol.md). Kb. 20 perc; a SEC_CONTACT környezeti változót kéri."""
import io
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
import requests
import yfinance as yf
from build_fundamentals import company, get
from build_insider_history import contact
from sim import HERE

D = HERE / "data"
NOT_COMMON = r"\b(?:Warrants?|Units?|Rights?|Preferred|Preference|Notes?|Debentures?|Subordinated)\b"  # whole words: United, Community, Bright stay
FIELDS = ["Open", "High", "Low", "Close", "Adj Close", "Volume", "Stock Splits"]


def listed(name):
    r = requests.get(f"https://www.nasdaqtrader.com/dynamic/symdir/{name}.txt", timeout=30, headers={"User-Agent": "StockSimulator research script"})
    r.raise_for_status()
    d = pd.read_csv(io.StringIO(r.text), sep="|", keep_default_na=False).rename(columns={"ACT Symbol": "Symbol", "Security Name": "Name"})
    d = d[(d["ETF"] == "N") & (d["Test Issue"] == "N") & (d["Name"] != "") & ~d["Name"].str.contains(NOT_COMMON, case=False) & ~d["Symbol"].str.contains("$", regex=False)]
    return d.assign(Symbol=d["Symbol"].str.replace(".", "-", regex=False))


def prices(tickers):
    frames, missing = [], list(tickers)
    for attempt in range(4):
        got = []
        for i in range(0, len(missing), 100):
            try:
                x = yf.download(missing[i:i + 100], start="2011-06-01", auto_adjust=False, actions=True, progress=False, threads=4)
            except Exception:  # rate limit: the missing ones are tried again below
                continue
            if x is None or x.empty:
                continue
            ok = x["Close"].columns[x["Close"].notna().any()]
            frames.append(x.loc[:, x.columns.get_level_values(1).isin(ok)].reindex(columns=FIELDS, level=0).astype("float32"))
            got += list(ok)
        missing = [t for t in missing if t not in set(got)]
        if not missing:
            break
        time.sleep(60 * (attempt + 1))
    return pd.concat(frames, axis=1), missing


def main():
    known = set(pd.read_csv(D / "nasdaq.csv", keep_default_na=False)["Symbol"])
    nyse, nasdaq = listed("otherlisted"), listed("nasdaqlisted")
    samples = {"A": nyse[nyse["Exchange"] == "N"], "B": nasdaq[~nasdaq["Symbol"].isin(known)]}
    h = contact()
    ciks = {v["ticker"]: int(v["cik_str"]) for v in get("https://www.sec.gov/files/company_tickers.json", h).values()}

    def facts(t):
        j = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{ciks[t]:010d}.json", h)
        return company(t, j.get("facts", {})) if j else None
    for s, d in samples.items():
        d[["Symbol", "Name"]].to_csv(D / f"holdout_{s}_names.csv", index=False)
        tickers = [t for t in d["Symbol"] if t in ciks]
        with ThreadPoolExecutor(6) as ex:
            f = pd.concat([x for x in ex.map(facts, tickers) if x is not None], ignore_index=True)
        for c in ("start", "end", "filed"):
            f[c] = pd.to_datetime(f[c], errors="coerce")
        f.assign(val=f["val"].astype(float)).dropna(subset=["end", "filed"]).to_parquet(D / f"holdout_{s}_facts.parquet")
        p, missing = prices(sorted(f["ticker"].unique()) + ["SPY"])
        p.to_parquet(D / f"holdout_{s}_prices.parquet")
        print(f"{s}: {len(d)} jegyzett, {len(tickers)} SEC-azonosítóval, {f['ticker'].nunique()} pénzügyi adattal, {p['Close'].shape[1] - 1} árfolyammal, {len(missing)} letöltés nélkül", flush=True)


if __name__ == "__main__":
    main()
