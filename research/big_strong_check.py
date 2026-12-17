"""A 'nagy és erős' szűrő (vol >= 80%, fundamentum felső 30%, cégérték >= 2 mrd USD) próbája: küszöbök, darabszám, válságok, kosarak, cégek kihagyása."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from sim import HERE
d = pd.read_parquet(HERE / "data" / "big_strong_cases.parquet"); d = d[d.rv >= .8]; L = d[d["rank"] >= .3]; E = {"2013–20": ("2013", "2021"), "2021–26": ("2021", "2027")}; per = lambda z, k: z[(z.day >= E[k][0]) & (z.day < E[k][1])]
big = lambda z, g: (z[f"r{g}"] < -.3); rule = lambda z, q=.7, m=2e9: z[(z["rank"] >= q) & (z.mc >= m)]
print("küszöbök, +10%: nettó / nagy bukás / cégek; a listához képest napi átlagban")
for q in (.5, .6, .7, .8):
    for m in (5e8, 1e9, 2e9, 3e9, 5e9):
        o = []
        for k in E:
            b, z = per(L, k), rule(per(d, k), q, m); x = (z.groupby("day")["y0.1"].mean() - b.groupby("day")["y0.1"].mean()).dropna(); o.append(f"{k}: {100*z['y0.1'].mean():+5.1f}% {100*big(z,.1).mean():4.1f}% ({z.ticker.nunique():3d}) {100*x.mean():+4.1f}")
        print(f"  fund {q:.0%}+, cég {m/1e9:>3.1f} mrd+  " + " | ".join(o))
print("\nnaponta hány cég marad (jeles napok):"); n = rule(d).groupby("day").size().reindex(np.sort(L.day.unique()), fill_value=0)
for k, (a, b) in E.items(): x = n[(n.index >= a) & (n.index < b)]; print(f"  {k}: medián {x.median():.0f}, legalább 1: {(x>0).mean():.0%}, legalább 5: {(x>=5).mean():.0%}")
print("\nválságonként (+10%): lista -> szűrt"); t = []
for e, b in L.groupby("ep"):
    z = rule(b); t.append((str(b.day.min())[:10], b.day.nunique(), b.groupby("day")["y0.1"].mean().mean(), z.groupby("day")["y0.1"].mean().mean() if len(z) else np.nan, big(b, .1).mean(), big(z, .1).mean() if len(z) else np.nan, z.ticker.nunique()))
t = pd.DataFrame(t, columns=["kezdet", "nap", "lista", "szűrt", "lista bukás", "szűrt bukás", "cég"]); print(t.round(3).to_string(index=False)); v = t.dropna(); print(f"jobb {int((v['szűrt'] > v['lista']).sum())} / {len(v)} válságban; átlag {v['lista'].mean():+.4f} -> {v['szűrt'].mean():+.4f}; legrosszabb {v['lista'].min():+.3f} -> {v['szűrt'].min():+.3f}")
print("\negy-egy cég kihagyása, 2021–26 nettó:"); z = rule(per(d, "2021–26")); r = pd.Series({k: z[z.ticker != k]["y0.1"].mean() for k in z.ticker.unique()}); print(f"  {100*r.min():.1f}% – {100*r.max():.1f}%"); w = z[~z["h0.1"]].groupby("ticker").size().sort_values(ascending=False).head(8); print("  legtöbb sikertelen nap:", w.to_dict())
g = z.groupby("ticker")["y0.1"].mean(); print(f"  cégenként egyenlő súllyal: {100*g.mean():+.1f}% (lista: {100*per(L,'2021–26').groupby('ticker')['y0.1'].mean().mean():+.1f}%)"); rng = np.random.default_rng(0); a = g.to_numpy(); print("  cégek szerinti hibahatár:", np.round(100 * np.quantile([rng.choice(a, len(a)).mean() for _ in range(4000)], [.025, .975]), 1))
print("\n5 papíros véletlen kosár egy jeles napon, 2021–26: legrosszabb 5%")
for nm, q in (("lista", per(L, "2021–26")), ("szűrt", z)):
    G = [x["y0.1"].to_numpy() for _, x in q.groupby("day") if len(x) >= 5]; s = [rng.choice(G[rng.integers(len(G))], 5, replace=False).mean() for _ in range(20000)]; print(f"  {nm}: átlag {100*np.mean(s):+.1f}%, legrosszabb 5% {100*np.quantile(s,.05):+.1f}%, legrosszabb 1% {100*np.quantile(s,.01):+.1f}% (napok {len(G)})")
