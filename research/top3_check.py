"""A top3_by_category.py hat jelöltje a napi lista 11. helyétől lefelé lévő papírokon (független papírok ugyanazokon a napokon)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from entry_study import actual_price_factor, net_returns
from sim import HERE
d = pd.read_parquet(HERE / "data" / "crash_panel.parquet"); d = d[(d.rv63 >= .8) & (d["rank"] >= .3)].reset_index(drop=True)
nq = pd.read_csv(HERE / "data" / "nasdaq.csv", keep_default_na=False); d = d[~d.ticker.isin(nq.loc[nq["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])].reset_index(drop=True)
k = d.sort_values(["day", "rank", "rv63"], ascending=[True, False, False]).groupby("day").cumcount() + 1; d["pos"] = k.reindex(d.index)
P = pd.read_parquet(HERE / "data" / "prices_all.parquet"); s = (P["Close"].astype(float) * actual_price_factor(P["Stock Splits"])).stack(); s.index.names = ["day", "ticker"]; d = d.merge(s.rename("price").reset_index().astype({"day": d.day.dtype}), on=["day", "ticker"], how="left")
hit = d["first_0.1"] <= 126; d["y"] = net_returns(np.where(hit, .1, d.end_126.astype(float)), 2000); d["crash"] = (~hit & (d.end_126 < -.3)).astype(float); d["hit"] = hit.astype(float)
def boot(x, reps=2000):
    g = x.groupby(x.index.to_period("M")).agg(["sum", "size"]).to_numpy(float); n = len(g); L = min(6, max(1, n // 4)); r = np.random.default_rng(0)
    return 100 * np.quantile([(lambda q: q[0] / q[1])(g[np.concatenate([np.arange(i, i + L) for i in r.integers(0, n - L + 1, int(np.ceil(n / L)))])[:n]].sum(0)) for _ in range(reps)], [.025, .975])
for tag, z0 in (("11. helytől lefelé", d[d.pos > 10]), ("minden jelölt", d)):
    print(f"\n== {tag}: a kategória szerinti legjobb harmad az összeshez képest, napi átlag (szp.); zárójelben: nagy bukás változása")
    for c, nm, up in (("lmc", "Cégméret: nagy", 1), ("bm", "Könyv/ár: magas", 1), ("ni_mc", "Nyereség/cégérték: magas", 1), ("ex63", "3 havi hozam: gyenge", 0), ("price", "Árfolyam: magas", 1), ("cash_mc", "Készpénz/cégérték: kevés", 0)):
        o = []
        for per, m in (("13-20 jel", (z0.day < "2021") & (z0.vix >= 24.5)), ("21-26 jel", (z0.day >= "2021") & (z0.vix >= 24.5)), ("13-20 minden", z0.day < "2021"), ("21-26 minden", z0.day >= "2021")):
            z = z0[m].dropna(subset=[c]); z = z[z.groupby("day").y.transform("size") >= 9]; r = z.groupby("day")[c].rank(pct=True); q = z[r > 2 / 3] if up else z[r <= 1 / 3]
            x = q.groupby("day").y.mean() - z.groupby("day").y.mean(); lo, hi = boot(x); o.append(f"{per}: {100*x.mean():+5.2f} [{lo:+.1f};{hi:+.1f}] ({100*(q.groupby('day').crash.mean()-z.groupby('day').crash.mean()).mean():+.1f})")
        print(f"{nm:26s} " + " | ".join(o))
z = d.dropna(subset=["lmc"]).copy(); z["mc"] = np.exp(z.lmc); print("\ncégméret-sávok, minden jelölt: nettó / találat / nagy bukás / papírok")
for lo, hi in ((0, 3e8), (3e8, 1e9), (1e9, 3e9), (3e9, 1e10), (1e10, 1e15)):
    b = z[(z.mc >= lo) & (z.mc < hi)]; print(f"{lo/1e9:5.1f}-{hi/1e9:<9.1f} mrd USD " + " | ".join(f"{n}: {100*x.y.mean():+5.1f}% {100*x.hit.mean():4.1f}% {100*x.crash.mean():4.1f}% ({x.ticker.nunique()})" for n, x in (("13-20 jel", b[(b.day < "2021") & (b.vix >= 24.5)]), ("21-26 jel", b[(b.day >= "2021") & (b.vix >= 24.5)]), ("13-20 minden", b[b.day < "2021"]), ("21-26 minden", b[b.day >= "2021"]))))
