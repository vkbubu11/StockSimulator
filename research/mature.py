import sys
sys.path.insert(0, r"C:\Users\biote\Claude Code\StockSimulator")
import numpy as np, pandas as pd
SP = r"C:\Users\biote\Claude Code\StockSimulator\data"
d = pd.read_parquet(SP + r"\regime_cases.parquet"); m = pd.read_parquet(SP + r"\macro.parquet"); v = m["^VIX"]; on = (v >= 24.5)
X = pd.DataFrame({"vix": v, **{f"c{w}": on.rolling(w).sum() for w in (10, 21, 42, 63)}})
q = pd.read_parquet(r"C:\Users\biote\Claude Code\StockSimulator\data\fund_scores.parquet")
s = d[d.vix >= 24.5].copy(); s["lost"] = (s.t126 < -.3).astype(float)
def daily(s):
    D = s.groupby("day").agg(y=("y", "mean"), lost=("lost", "mean"), hit=("t126", lambda x: (x >= .0999).mean()), n=("y", "size")); D = D[D.n >= 5].join(X.drop(columns="vix")).join(X.vix.rename("v"))
    g = np.r_[True, np.diff(D.index.to_numpy()) > np.timedelta64(30, "D")]; D["ep"] = np.cumsum(g); return D
D = daily(s); old = D.index < "2013"; R = {"baseline": lambda D: D.v > 0}
for w, ks in ((10, (3, 5, 8)), (21, (3, 5, 10, 15)), (42, (5, 10, 20)), (63, (5, 10, 20, 30))):
    for k in ks: R[f"{k}+ signal days of last {w}"] = lambda D, w=w, k=k: D[f"c{w}"] >= k
for t in (27, 30, 35): R[f"VIX>={t}"] = lambda D, t=t: D.v >= t
for t in (30, 35):
    for w, k in ((21, 5), (21, 10), (63, 10), (63, 20)): R[f"VIX>={t} or {k}+ of {w}"] = lambda D, t=t, w=w, k=k: (D.v >= t) | (D[f"c{w}"] >= k)
def st(D, r): z = D[r]; return z.y.mean(), z.lost.mean(), len(z) / len(D), z.ep.nunique()
def boot(D, r, reps=4000):
    g = pd.DataFrame({"a": D.y * r, "b": r * 1., "c": D.y, "e": 1., "l": D.lost * r, "m": D.lost}).groupby(D.ep).sum().to_numpy(); n = len(g); R_ = np.random.default_rng(0); o = []
    for _ in range(reps):
        z = g[R_.integers(0, n, n)].sum(0); o.append((z[0] / z[1] - z[2] / z[3], z[4] / z[1] - z[5] / z[3]) if z[1] else (np.nan, np.nan))
    return np.nanquantile(np.array(o), [.025, .975], axis=0)
t = []
for k, f in R.items():
    r = f(D); a, b = st(D[old], r[old]), st(D[~old], r[~old]); t.append((k, *a, *b))
t = pd.DataFrame(t, columns=["rule", "old net", "old lost", "old share", "old ep", "new net", "new lost", "new share", "new ep"]).sort_values("old net", ascending=False); print("selection period 1998-2012 | check period 2013-2026 (daily means, no fundamental filter)"); print(t.round(4).to_string(index=False))
ok = t[(t["old share"] >= .5) & (t.rule != "baseline")]; best = ok.iloc[0].rule; print("\nchosen on 1998-2012 (best net among rules keeping >=50% of signal days):", best)
s2 = pd.merge_asof(s[s.day >= "2013"].sort_values("day").astype({"day": "datetime64[ns]"}), q.sort_values("date").astype({"date": "datetime64[ns]"}), left_on="day", right_on="date", by="ticker", tolerance=pd.Timedelta(days=40)); F = daily(s2[s2["rank"] >= .3])
for nm, Z in (("no fundamental filter", D), ("with fundamental filter", F)):
    for per, a, b in (("1998-2003", "1998", "2004"), ("2004-2012", "2004", "2013"), ("2013-2020", "2013", "2021"), ("2021-2026", "2021", "2027"), ("2013-2026", "2013", "2027")):
        z = Z[(Z.index >= a) & (Z.index < b)]
        if not len(z): continue
        for k in dict.fromkeys((best, "VIX>=30")):
            r = R[k](z); c = boot(z, r); x = z[r]; print(f"{nm:24s} {per} {k:28s} net {z.y.mean():+.4f} -> {x.y.mean():+.4f} change CI [{c[0,0]:+.4f},{c[1,0]:+.4f}] lost>30% {z.lost.mean():.3f} -> {x.lost.mean():.3f} CI [{c[0,1]:+.3f},{c[1,1]:+.3f}] hit {z.hit.mean():.3f}->{x.hit.mean():.3f} days kept {len(x)}/{len(z)} episodes {z.ep.nunique()}; skipped net {z[~r].y.mean():+.4f} lost {z[~r].lost.mean():.3f}")
print("\nby position inside the episode (n-th signal day), all eras"); D["nth"] = D.groupby("ep").cumcount() + 1; print(D.groupby([pd.cut(D.nth, [0, 1, 3, 5, 10, 20, 40, 999]), np.where(D.index < "2013", "1998-2012", "2013-2026")]).agg(net=("y", "mean"), lost=("lost", "mean"), days=("y", "size"), ep=("ep", "nunique")).unstack().round(3).to_string())
print("\nnow:", X.tail(3).round(2).to_string())
