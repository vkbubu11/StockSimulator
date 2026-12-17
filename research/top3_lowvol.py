"""A napi 10 ajánlásból (fundamentum szerinti sorrend) a 3 legkisebb volatilitású papír, összevetve a többi választással."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from entry_study import net_returns
from sim import HERE
d = pd.read_parquet(HERE / "data" / "rank_cases.parquet"); d = d[(d.rv63 >= .8) & (d["rank"] >= .3)].copy()
nq = pd.read_csv(HERE / "data" / "nasdaq.csv", keep_default_na=False); d = d[~d.ticker.isin(nq.loc[nq["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])]
k = d.sort_values(["day", "rank", "rv63"], ascending=[True, False, False]).groupby("day").cumcount() + 1; d["pos"] = k.reindex(d.index); t = d[d.pos <= 10].copy()
t = t[t.groupby("day").ticker.transform("size") == 10]; t["v"] = t.groupby("day").rv63.rank(method="first"); rng = np.random.default_rng(0); t["u"] = pd.Series(rng.random(len(t)), t.index).groupby(t.day).rank()
P = {"all 10": t.v > 0, "3 lowest vol": t.v <= 3, "3 middle vol": t.v.between(5, 7), "3 highest vol": t.v >= 8, "3 random": t.u <= 3, "3 best score": t.pos <= 3, "5 lowest vol": t.v <= 5}
def boot(a, b, reps=2000):  # daily basket difference, 6-month blocks
    x = (a - b).dropna(); g = x.groupby(x.index.to_period("M")).agg(["sum", "size"]).to_numpy(float); n = len(g); L = min(6, max(1, n // 4)); r = np.random.default_rng(0)
    z = [g[np.concatenate([np.arange(i, i + L) for i in r.integers(0, n - L + 1, int(np.ceil(n / L)))])[:n]].sum(0) for _ in range(reps)]; return np.quantile([q[0] / q[1] for q in z], [.025, .975])
for G in (.1, .05):
    hit = t[f"first_{G}"] <= 126; r = np.where(hit, G, t.end_126.astype(float)); t["y"], t["hit"], t["crash"], t["r"] = net_returns(r, 2000), hit, ~hit & (t.end_126 < -.3), r
    for per, m in (("2013-2020", t.day < "2021"), ("2021-2026", t.day >= "2021")):
        for sn, s in (("VIX signal", t.vix >= 24.5), ("all days", t.vix > 0)):
            z = t[m & s]; base = z.groupby("day").y.mean(); print(f"\n+{G:.0%} {per} {sn}: days {z.day.nunique()} months {z.day.dt.to_period('M').nunique()}")
            for nm, p in P.items():
                x = z[p.reindex(z.index)]; b = x.groupby("day").y.mean(); c = boot(b, base) if nm != "all 10" else (0, 0)
                print(f"  {nm:14s} net {x.y.mean():+.4f} change {b.mean()-base.mean():+.4f} [{c[0]:+.4f},{c[1]:+.4f}] hit {x.hit.mean():.3f} big loss {x.crash.mean():.3f} avg loss {x.r[~x.hit].mean():+.3f} | basket: worst 5% of days {b.quantile(.05):+.3f} losing days {(b<0).mean():.2f} | median vol {x.rv63.median():.2f} stocks {x.ticker.nunique()}")
