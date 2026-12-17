"""Egyéni cégek a VIX-jelre: cégméret × fundamentum × volatilitás, a mostani listához képest ugyanazokon a napokon (126 nap, díjakkal)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from entry_study import net_returns
from fundamentals import days, split_cum
from sim import HERE
D = HERE / "data"; d = pd.read_parquet(D / "universe_cases.parquet"); d = d[(d.vix >= 24.5) & (d.day >= "2013") & d["rank"].notna()].copy(); d["ticker"] = d.ticker.astype(str)
P = pd.read_parquet(D / "prices_all.parquet"); F = pd.read_parquet(D / "fundamentals.parquet"); F = F[(F["item"] == "shares") & (F.val > 0)]; parts = []
for tk, g in d.groupby("ticker"):  # market value from the last share count filed before the decision day, adjusted for later splits
    f = F[F.ticker == tk]
    if not len(f): continue
    cum = split_cum(P["Stock Splits"][tk]); end = cum(10**6); f = f.assign(n=f.val * np.exp(end - np.array([cum(x) for x in days(f.end)]))).sort_values(["filed", "end"])
    c = P["Close"][tk].astype(float).reindex(g.day).to_numpy(); z = pd.merge_asof(g.sort_values("day").astype({"day": "datetime64[ns]"}), f[["filed", "n"]].astype({"filed": "datetime64[ns]"}), left_on="day", right_on="filed", allow_exact_matches=False, tolerance=pd.Timedelta(days=400)); z["mc"] = c * z.n; parts.append(z.drop(columns=["filed", "n"]))
d = pd.concat(parts, ignore_index=True); sd = np.sort(d.day.unique()); ep = pd.Series(np.cumsum(np.r_[True, np.diff(sd) > np.timedelta64(30, "D")]), sd); d["ep"] = d.day.map(ep); print("esetek", len(d), "cégérték ismert", d.mc.notna().mean().round(2))
E = {"2013–20": d.day < "2021", "2021–26": d.day >= "2021"}; R = {}
for g in (.05, .1): hit = d[f"f{int(g*100)}"] <= 126; r = np.where(hit, g, d.e126.astype(float)); d[f"r{g}"], d[f"y{g}"], d[f"h{g}"] = r, net_returns(r, 2000), hit
LIST = (d.rv >= .8) & (d["rank"] >= .3); V = {"vol 30–50%": (d.rv >= .3) & (d.rv < .5), "vol 40–65%": (d.rv >= .4) & (d.rv < .65), "vol 50–80%": (d.rv >= .5) & (d.rv < .8), "vol 80%+": d.rv >= .8}
rules = {"MOSTANI LISTA (vol 80%+, fund 30%+)": LIST}
for v, a in V.items():
    for q in (.3, .7):
        for m in (0, 2e9, 1e10):
            if (v, q, m) != ("vol 80%+", .3, 0): rules[f"{v}, fund {q:.0%}+, cég {m/1e9:.0f} mrd+"] = a & (d["rank"] >= q) & (d.mc >= m)
def boot(x, e, reps=2000):
    g = pd.DataFrame({"x": x, "e": e}).groupby("e").x.agg(["sum", "size"]).to_numpy(float); k = np.random.default_rng(0); return np.quantile([(lambda q: q[0] / q[1])(g[k.integers(0, len(g), len(g))].sum(0)) for _ in range(reps)], [.025, .975])
for g in (.05, .1):
    print(f"\n+{g:.0%} | nettó · találat · átl. veszteség · 30%+ bukás · legrosszabb 5% · cégek | és a listához képest napi átlagban [95%]"); base = {k: d[LIST & m].groupby("day")[f"y{g}"].mean() for k, m in E.items()}; cr = {k: (d[f"r{g}"] < -.3)[LIST & m].groupby(d.day).mean() for k, m in E.items()}
    for nm, p in rules.items():
        o = []
        for k, m in E.items():
            z = d[p & m]
            if z.ticker.nunique() < 15: o.append("kevés cég"); continue
            r = z[f"r{g}"]; t = f"{100*z[f'y{g}'].mean():+5.1f}% {100*z[f'h{g}'].mean():3.0f}% {100*r[~z[f'h{g}']].mean():+4.0f}% {100*(r<-.3).mean():4.1f}% {100*r.quantile(.05):+4.0f}% ({z.ticker.nunique()})"
            if nm[0] != "M": x = (z.groupby("day")[f"y{g}"].mean() - base[k]).dropna(); c = boot(x.to_numpy(), ep.reindex(x.index).to_numpy()); y = ((r < -.3).groupby(z.day).mean() - cr[k]).dropna(); cc = boot(y.to_numpy(), ep.reindex(y.index).to_numpy()); t += f" net {100*x.mean():+4.1f} [{100*c[0]:+.1f};{100*c[1]:+.1f}] buk {100*y.mean():+4.1f} [{100*cc[0]:+.1f};{100*cc[1]:+.1f}]"
            o.append(f"{k}: {t}")
        print(f"{nm:40s} " + " | ".join(o))
d.to_parquet(D / "big_strong_cases.parquet")
