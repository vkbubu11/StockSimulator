import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import re
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from build_fundamentals import get, contact
from sim import HERE
h = contact(); ciks = {v["ticker"]: int(v["cik_str"]) for v in get("https://www.sec.gov/files/company_tickers.json", h).values()}
tk = sorted(set(pd.read_parquet(HERE / "data" / "fund_scores.parquet")["ticker"]) & set(ciks))
KEEP = re.compile(r"^(NT 10-|424B[2-5]|S-1|S-3|S-8|8-K|10-K|10-Q|1-A|DEF 14C|PRE 14A|25|15-)")
def rows(t, f):
    return [(t, a, b, c) for a, b, c in zip(f["form"], f["filingDate"], f.get("items", [""] * len(f["form"]))) if KEEP.match(a)]
def one(t):
    try:
        j = get(f"https://data.sec.gov/submissions/CIK{ciks[t]:010d}.json", h); r = rows(t, j["filings"]["recent"])
        for x in j["filings"].get("files", []):
            if x["filingTo"] >= "2012-01-01": r += rows(t, get("https://data.sec.gov/submissions/" + x["name"], h))
        return r
    except Exception as e:
        print(t, type(e).__name__, flush=True); return []
with ThreadPoolExecutor(6) as ex: out = [r for x in ex.map(one, tk) for r in x]
d = pd.DataFrame(out, columns=["ticker", "form", "filed", "items"]); d["filed"] = pd.to_datetime(d["filed"]); d = d[d.filed >= "2012-01-01"]
d.to_parquet(HERE / "data" / "events.parquet")
print(len(d), d.ticker.nunique(), "of", len(tk)); print(d.form.value_counts().head(25).to_dict())
i = d[d.form.str.startswith("8-K")]["items"].str.split(",").explode().value_counts(); print(i.head(30).to_dict())
