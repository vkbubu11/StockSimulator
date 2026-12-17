import sys
sys.path.insert(0, r"C:\Users\biote\Claude Code\StockSimulator")
import numpy as np, pandas as pd
from entry_study import net_returns
d = pd.read_parquet(r"C:\Users\biote\Claude Code\StockSimulator\data\regime_cases.parquet")
s = d[d.vix >= 24.5].copy(); s["lost"] = (s.t126 < -.3).astype(float); days = np.sort(s.day.unique()); gap = np.r_[True, np.diff(days) > np.timedelta64(30, "D")]; ep = dict(zip(days, np.cumsum(gap))); s["ep"] = s.day.map(ep)
E = {"1998-2003": ("1998", "2004"), "2004-2012": ("2004", "2013"), "2013-2020": ("2013", "2021"), "2021-2026": ("2021", "2027")}
R = {"VIX >=10% below 20d peak": s.vix_max20 <= .9, "VIX >=15% below 20d peak": s.vix_max20 <= .85, "VIX >= 30": s.vix >= 30, "VIX >= 35": s.vix >= 35, "no tightening (3m bill 12m change <= 0.25)": s.irx_chg252 <= .25, "SPX above 200d avg": s.spx_ma200 > 0, "200d avg rising": s.ma200_slope > 0,
     "high within 63 days": s.days_high <= 63, "VIX spike (>=1.2x 63d mean)": s.vix_ma63 >= 1.2, "VIX/VIX3M >= 1": s.vix3m >= 1, "VIX below 24.5 on most of last 63d": s.vix_days63 < .5}
def boot(x, m, col, reps=2000):  # rule minus all signal days, resampling whole episodes
    g = pd.DataFrame({"a": x[col] * m, "b": m * 1., "c": x[col], "e": 1.}).groupby(x.ep).sum().to_numpy(); n = len(g); r = np.random.default_rng(0); f = lambda z: z[0] / z[1] - z[2] / z[3] if z[1] else np.nan
    return f(g.sum(0)), np.nanquantile([f(g[r.integers(0, n, n)].sum(0)) for _ in range(reps)], [.025, .975]), n
print("equal weight per case; baseline by era:"); print({k: (round(float(s.y[(s.day >= a) & (s.day < b)].mean()), 4), round(float(s.lost[(s.day >= a) & (s.day < b)].mean()), 3), int(s.ep[(s.day >= a) & (s.day < b)].nunique())) for k, (a, b) in E.items()})
s["w"] = 1 / s.groupby("day").y.transform("size"); D = s.groupby("day").agg(y=("y", "mean"), lost=("lost", "mean"), ep=("ep", "first"), n=("y", "size")); D = D[D.n >= 5]
for k, m in R.items():
    md = m.groupby(s.day).first().reindex(D.index); o = []
    for e, (a, b) in E.items():
        z = (D.index >= a) & (D.index < b); q = z & md.to_numpy(bool); o.append(f"{q.sum()/max(z.sum(),1):.2f} net {D.y[q].mean()-D.y[z].mean():+.3f} lost {D.lost[z].mean():.3f}->{D.lost[q].mean():.3f}" if q.sum() > 4 else "few days")
    x = D.reset_index(); a, c, n = boot(x, md.to_numpy(bool), "y"); a2, c2, _ = boot(x, md.to_numpy(bool), "lost"); print(f"{k:42s} | " + " | ".join(o) + f" || all: net {a:+.4f} [{c[0]:+.4f},{c[1]:+.4f}] lost {a2:+.4f} [{c2[0]:+.4f},{c2[1]:+.4f}] ep {n}")
print("\nworst episodes:"); print(s.groupby("ep").agg(start=("day", "min"), end=("day", "max"), days=("day", "nunique"), n=("y", "size"), net=("y", "mean"), lost=("lost", "mean")).sort_values("net").round(3).head(10).to_string())
# spreading money inside an episode: all on the first signal day / one fifth on each of the first 5 weekly signal dates / equal over all its signal days
o = []
for e, g in D.groupby("ep"):
    y, t = g.y.to_numpy(), g.index; wk = pd.Series(y, t).groupby(((t - t[0]).days // 7)).first().to_numpy(); o.append((t[0], y[0], np.r_[wk[:5]].sum() / 5, np.r_[wk[:5]].mean(), y.mean(), y.min()))
q = pd.DataFrame(o, columns=["start", "first day", "weekly fifths, rest cash", "weekly mean", "all days", "worst"]); print("\nper episode (equal weight)", len(q)); print(q.drop(columns=["start", "worst"]).agg(["mean", "std", "min", lambda v: v.quantile(.05)]).round(4).to_string())
