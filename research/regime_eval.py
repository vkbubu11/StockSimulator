import sys
sys.path.insert(0, r"C:\Users\biote\Claude Code\StockSimulator")
import numpy as np, pandas as pd
from entry_study import net_returns
d = pd.read_parquet(r"C:\Users\biote\Claude Code\StockSimulator\data\regime_cases.parquet"); E = {"1998-2003": ("1998", "2004"), "2004-2012": ("2004", "2013"), "2013-2020": ("2013", "2021"), "2021-2026": ("2021", "2027")}; nr = lambda x: net_returns(x.to_numpy(float), 2000).mean()
print("exit rules and the VIX signal by era (no fundamental filter)")
for k, (a, b) in E.items():
    z = d[(d.day >= a) & (d.day < b)]
    for lab, m in (("VIX>=24.5", z.vix >= 24.5), ("VIX<24.5", z.vix < 24.5)):
        q = z[m]; f = q.dropna(subset=["t252", "t189"]); print(f"{k} {lab:9s} n {len(q):7d} stocks {q.ticker.nunique():4d} days {q.day.nunique():4d} net126 {q.y.mean():+.4f} hit {(q.t126>=.0999).mean():.3f} lost>30% {(q.t126<-.3).mean():.3f} | decay {nr(q.decay)-q.y.mean():+.4f} lost30 {(q.decay<-.3).mean():.3f} | 189d {nr(f.t189)-nr(f.t126):+.4f} 252d {nr(f.t252)-nr(f.t126):+.4f} 63d {nr(q.t63)-q.y.mean():+.4f}")
s = d[d.vix >= 24.5]; D = s.groupby("day").agg(y=("y", "mean"), n=("y", "size"), **{c: (c, "first") for c in d.columns[list(d.columns).index("vix"):list(d.columns).index("y")]}); D = D[D.n >= 5]
print("\nsignal days: Spearman of the daily mean result with regime variables by era | mean result low / mid / high third")
V = [c for c in D if c not in ("y", "n")]; o = []
for c in V:
    r = []; tt = []
    for k, (a, b) in E.items():
        z = D.loc[a:str(int(b) - 1)].dropna(subset=[c]); r.append(z[c].corr(z.y, method="spearman") if len(z) > 30 else np.nan); g = z.y.groupby(pd.qcut(z[c].rank(method="first"), 3, labels=False)).mean() if len(z) > 30 else [np.nan] * 3; tt.append("/".join(f"{x:+.3f}" for x in g))
    o.append((c, r, tt))
for c, r, tt in sorted(o, key=lambda z: -abs(np.nansum(np.sign(z[1]))) - abs(np.nanmean(z[1]))): print(f"{c:12s} " + " ".join(f"{x:+.2f}" for x in r) + " | " + " | ".join(tt))
