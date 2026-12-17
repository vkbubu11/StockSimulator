"""Egyszerre egy cég, minden pénz benne, +10%-ig (legfeljebb 126 ill. 504 nap). Minden jeles napon, amikor szabad a pénz, véletlen választás a jelöltek közül."""
import sys
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
M = pd.read_parquet("data/one_cases.parquet"); M = M[(M.era == "new") & (M.vix >= 24.5) & (M.rv63 >= .8) & (M.mc >= 2e9) & (M["rank"] >= .7) & (M.dv >= 1e6)].copy()
K = M[(M.seen >= 126) | (M.t10 > 0)]; K = K[K.day < "2026-06-16"]; y = K[K.ret756 <= 0]
print("jelölt esetek", len(y), "cég", y.ticker.nunique(), "napok", y.day.nunique(), "jeles napok", K.day.nunique(), {p: (int(z.day.nunique()), int(K[K.day.dt.year == p].day.nunique())) for p, z in y.groupby(y.day.dt.year)})
print("nem érte el 126 napon belül:\n", y[~((y.t10 > 0) & (y.t10 <= 126))][["day", "ticker", "t10", "r126", "mae", "ret756", "mc"]].to_string())
print("napok a célig, %-osok", y.t10[y.t10 > 0].quantile([.25, .5, .75, .9, .95, .99, 1]).to_dict(), "közben esés", y.mae.quantile([.5, .25, .1, .05, .01, 0]).round(3).to_dict())
g = y.sort_values("day").groupby("ticker").agg(n=("day", "size"), first=("day", "min"), last=("day", "max"), fail=("t10", lambda t: ((t == 0) | (t > 126)).mean()), med=("t10", "median"), mae=("mae", "min"), r3=("ret756", "mean"), mc=("mc", lambda v: v.mean() / 1e9), rank=("rank", "mean")); print(g.round(2).to_string())
days = pd.read_parquet("data/macro.parquet")["^GSPC"].dropna().index; pos = pd.Series(np.arange(len(days)), days)
def sim(z, T, r):
    by = {d: x for d, x in z.groupby("day")}; free, w, n, bad, dur, low = days[0], 1., 0, 0, 0, 1.
    for d in sorted(by):
        if d < free: continue
        x = by[d].iloc[r.integers(len(by[d]))]; ok = 0 < x.t10 <= T; ret = .1 if ok else x[f"r{T}"]; k = int(x.t10) if ok else T
        if not np.isfinite(ret): continue
        w *= (1 + ret) * (1 - .0045) ** 2; n += 1; bad += not ok; dur += k; low = min(low, w); free = days[min(pos[d] + k + 1, len(days) - 1)]
    return w, n, bad, dur / max(n, 1)
for nm, z in (("mai lista", K), ("+ 3 éve nem volt olcsóbb", y), ("a lista többi cége", K[~(K.ret756 <= 0)])):
    for a, b in (("2013", "2021"), ("2021", "2027"), ("2013", "2027")):
        q = z[(z.day >= a) & (z.day < b)]
        for T in (126, 504):
            r = np.random.default_rng(1); s = np.array([sim(q, T, r) for _ in range(1000)]); print(f"{nm:26s} {a}-{int(b)-1} max {T}: ügylet {s[:,1].mean():.1f}, sikertelen {100*s[:,2].sum()/s[:,1].sum():.1f}%, hibátlan sorozat {100*(s[:,2]==0).mean():.0f}%, végösszeg x{np.median(s[:,0]):.2f} [5%: {np.quantile(s[:,0],.05):.2f}, legrosszabb {s[:,0].min():.2f}], tartás {s[:,3].mean():.0f} nap")
