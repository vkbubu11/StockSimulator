"""A #32 adatai a SEC ingyenes forrásaiból -> data/distress_facts.parquet, data/bankruptcy_events.parquet
- Pénzügyi számok: minden XBRL-beadó cég (a megszűntek is) a companyfacts tömeges csomagjából, az első beadás napjával.
- Csődesemény: 8-K bejelentés, amelynek tételei között szerepel az 1.03 (csőd vagy csődgondnokság), teljes szövegű keresésből.
Kb. 30 perc; a SEC_CONTACT környezeti változót kéri."""
import io
import json
import sys
import time
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
import requests
from build_fundamentals import company, get
from build_insider_history import contact
from sim import HERE

D = HERE / "data"
BULK = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"


def events(h, first=2009, last=2026):
    """Minden 8-K, amely az 1.03-as tételt jelenti: cik, beadás napja, cég neve."""
    rows = []
    for year in range(first, last + 1):
        for start, end in ((f"{year}-01-01", f"{year}-06-30"), (f"{year}-07-01", f"{year}-12-31")):
            offset = 0
            while True:
                url = f"https://efts.sec.gov/LATEST/search-index?q=%22Item%201.03%22&forms=8-K&dateRange=custom&startdt={start}&enddt={end}&from={offset}"
                for attempt in range(5):  # the search service sometimes answers with an error document
                    j = get(url, h)
                    if j and "hits" in j:
                        break
                    time.sleep(10 * (attempt + 1))
                else:
                    raise RuntimeError(f"A SEC keresője nem válaszolt: {url}")
                hits = j["hits"]["hits"] if j else []
                for x in hits:
                    s = x["_source"]
                    if "1.03" in (s.get("items") or []):
                        rows += [(int(c), s["file_date"], n) for c, n in zip(s["ciks"], s.get("display_names") or [""] * len(s["ciks"]))]
                offset += len(hits)
                if not hits or offset >= min(j["hits"]["total"]["value"], 10000):
                    break
    e = pd.DataFrame(rows, columns=["cik", "filed", "name"]).drop_duplicates(["cik", "filed"])
    return e.assign(filed=pd.to_datetime(e["filed"])).sort_values(["cik", "filed"])


def facts(h):
    """Az ismert tételek minden cégre a tömeges csomagból (a fájl a letöltés után törlődik)."""
    path, mine = D / "companyfacts.zip", False
    if not path.exists():
        mine = True
        with requests.get(BULK, headers=h, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(path, "wb") as f:
                for chunk in r.iter_content(1 << 22):
                    f.write(chunk)
    parts = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            j = json.loads(z.read(name))
            d = company(int(j.get("cik", 0)), j.get("facts", {}))
            if d is not None:
                parts.append(d.rename(columns={"ticker": "cik"}).assign(name=j.get("entityName", "")))
    f = pd.concat(parts, ignore_index=True)
    for c in ("start", "end", "filed"):
        f[c] = pd.to_datetime(f[c], errors="coerce")
    if mine:  # only a file this run downloaded
        path.unlink()
    return f.assign(val=f["val"].astype(float)).dropna(subset=["end", "filed"])


def main():
    h = contact()
    e = events(h)
    e.to_parquet(D / "bankruptcy_events.parquet")
    print(f"{len(e)} csődbejelentés, {e['cik'].nunique()} cég", flush=True)
    f = facts(h)
    f.to_parquet(D / "distress_facts.parquet")
    print(f"{f['cik'].nunique()} cég pénzügyi adattal, {len(f):,} adat; ebből csődbe ment: {f['cik'].isin(set(e['cik'])).groupby(f['cik']).first().sum()}")


if __name__ == "__main__":
    main()
