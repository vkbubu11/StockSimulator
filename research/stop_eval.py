import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from sim import HERE
from entry_study import net_returns
d = pd.read_parquet(HERE / "data" / "stop_cases.parquet")
R = ["none", "fix5", "fix8", "fix10", "fix15", "fix20", "fix25", "fix30", "fix40", "fix50", "fix60", "vol1", "vol1.5", "vol2", "vol3", "weak"]
def ci(x, y, mo, reps=2000):
    t = pd.DataFrame({"a": x - y, "n": 1.}).groupby(np.asarray(mo)).sum().to_numpy(); n = len(t); k = min(6, max(1, n // 4)); r = np.random.default_rng(0)
    b = [(lambda z: z[0] / z[1])(t[np.concatenate([np.arange(s, s + k) for s in r.integers(0, n - k + 1, int(np.ceil(n / k)))])[:n]].sum(0)) for _ in range(reps)]
    return np.quantile(b, [.025, .975])
for g in (.1, .05):
    for per, m in (("2013-20", d.day < "2021"), ("2021-26", d.day >= "2021")):
        for sn, sg in (("VIX signal", d.vix >= 24.5), ("all days", d.vix > 0)):
            z = d[m & sg]; b = net_returns(z[f"{g}|none"].to_numpy(float), 2000); print(f"\n+{g:.0%} {per} {sn} n {len(z)} months {z.day.dt.to_period('M').nunique()}")
            for k in R:
                r = z[f"{g}|{k}"].to_numpy(float); y = net_returns(r, 2000); hit = np.isclose(r, g, atol=1e-6); lo, hi = ci(y, b, z.day.dt.to_period("M").astype(str)) if k != "none" else (0, 0)
                tie = z[f"{g}|{k}|tie"].mean() if f"{g}|{k}|tie" in z else 0
                print(f"  {k:7s} net {y.mean():+.4f} vs none {y.mean()-b.mean():+.4f} [{lo:+.4f},{hi:+.4f}] hit {hit.mean():.3f} avg loss {r[~hit].mean():+.3f} worst5% {np.quantile(r,.05):+.2f} lost>30% {(r<-.3).mean():.3f} days {z[f'{g}|{k}|d'].mean():.0f} sd {y.std():.3f} tie {tie:.3f}")
