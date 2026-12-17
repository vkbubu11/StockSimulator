"""Hosszú távú visszafordulás (De Bondt–Thaler 1985): kevesebb-e a bukó, ha a cég 3 éve nem volt olcsóbb? Jeles napok; epizód-bootstrap."""
import sys
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8"); pd.set_option("display.width", 250)
M = pd.read_parquet("data/one_cases.parquet"); M = M[((M.seen >= 126) | (M.t10 > 0)) & (M.vix >= 24.5)].copy(); M["f"] = 100. * ~((M.t10 > 0) & (M.t10 <= 126))
d = np.sort(M.day.unique()); M["ep"] = M.day.map(dict(zip(d, np.cumsum(np.r_[True, np.diff(d) > np.timedelta64(30, "D")]))))
M["per"] = np.where(M.era == "old", np.where(M.day < "2005", "98-04", "05-12"), np.where(M.day < "2021", "13-20", "21-26"))
def ci(z, m, n=2000):
    g = pd.DataFrame({"a": z.f * m, "b": m * 1., "c": z.f * ~m, "d": (~m) * 1.}).groupby(z.ep).sum().to_numpy(); r = np.random.default_rng(0); h = lambda q: q[0] / q[1] - q[2] / q[3] if q[1] and q[3] else np.nan
    return np.nanquantile([h(g[r.integers(0, len(g), len(g))].sum(0)) for _ in range(n)], [.025, .975]).round(1)
big = (M.mc >= 2e9) & (M["rank"] >= .7)
U = {"old vol80 dv20M": (M.era == "old") & (M.rv63 >= .8) & (M.dv >= 2e7), "old vol50-80 dv20M": (M.era == "old") & M.rv63.between(.5, .8) & (M.dv >= 2e7), "old vol50+ dv5-20M": (M.era == "old") & (M.rv63 >= .5) & M.dv.between(5e6, 2e7),
     "lista vol80": big & (M.rv63 >= .8), "nagy+erős 50-80": big & M.rv63.between(.5, .8), "kicsi erős 50+": (M.mc < 2e9) & (M["rank"] >= .7) & (M.rv63 >= .5) & (M.dv >= 5e6), "nagy gyengébb 50+": (M.mc >= 2e9) & (M["rank"] < .7) & (M.rv63 >= .5)}
for cut in (0., -.2, .2):
    print(f"\nret756 <= {cut}")
    for k, u in U.items():
        for p, z in M[u].groupby("per"):
            y = z[z.ret756.notna()]; a = y.ret756 <= cut; q = y[a]
            print(f"{k:22s} {p}  igen {q.f.mean():5.1f}% (n {len(q):5d}, cég {q.ticker.nunique():3d}, epizód {q.ep.nunique():2d})  nem {y.f[~a].mean():5.1f}%  fiatal {z.f[z.ret756.isna()].mean():5.1f}%  kül. {ci(y, a)}  bukó r126 {q.r126[q.f>0].mean()*100:.0f}/{y.r126[~a & (y.f>0)].mean()*100:.0f}")
