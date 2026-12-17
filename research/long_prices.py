import sys, time, logging
sys.path.insert(0, r"C:\Users\biote\Claude Code\StockSimulator")
import pandas as pd, yfinance as yf
from sim import HERE
logging.getLogger("yfinance").setLevel(logging.CRITICAL)
c = pd.read_parquet(HERE / "data" / "prices_all.parquet")["Close"]; first = c.apply(lambda x: x.first_valid_index()); miss = [t for t in first[first < "2012-06-01"].index if not t.startswith("^")]; want = len(miss); fr = []
for a in range(10):
    got = []
    for i in range(0, len(miss), 40):
        try: d = yf.download(miss[i:i + 40], start="1998-01-01", end="2013-07-31", auto_adjust=False, progress=False, threads=2)
        except Exception: d = {}
        ok = d["Close"].columns[d["Close"].notna().any()] if "Close" in d else []
        if len(ok): fr.append(d.loc[:, d.columns.get_level_values(1).isin(ok)][["Open", "High", "Low", "Close", "Volume"]].astype("float32")); got += list(ok)
        else: time.sleep(60)
        time.sleep(1.5)
    miss = [t for t in miss if t not in set(got)]; print(a, len(got), "missing", len(miss), flush=True)
    if len(miss) < want * .03: break
    time.sleep(120)
o = pd.concat(fr, axis=1); o = o.loc[:, ~o.columns.duplicated()].sort_index(); o.to_parquet(r"C:\Users\biote\Claude Code\StockSimulator\data\prices_9813.parquet"); print(o.shape, "of", want)
