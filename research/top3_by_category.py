"""A napi 10 ajánlásból a 3 legkisebb / 3 legnagyobb papír minden kategória szerint, mind a tízhez képest (+10% / +5%, 126 nap, díjakkal)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import joblib
import numpy as np, pandas as pd
from entry_study import actual_price_factor, net_returns
from sim import HERE
d = pd.read_parquet(HERE / "data" / "crash_panel.parquet"); d = d[(d.rv63 >= .8) & (d["rank"] >= .3)].reset_index(drop=True)
nq = pd.read_csv(HERE / "data" / "nasdaq.csv", keep_default_na=False); d = d[~d.ticker.isin(nq.loc[nq["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])]
k = d.sort_values(["day", "rank", "rv63"], ascending=[True, False, False]).groupby("day").cumcount() + 1; d["pos"] = k.reindex(d.index); t = d[d.pos <= 10].copy(); t = t[t.groupby("day").ticker.transform("size") == 10].reset_index(drop=True)
P = pd.read_parquet(HERE / "data" / "prices_all.parquet", columns=None); px = P["Close"].astype(float) * actual_price_factor(P["Stock Splits"]); s = px.stack(); s.index.names = ["day", "ticker"]; t = t.merge(s.rename("price").reset_index().astype({"day": t.day.dtype}), on=["day", "ticker"], how="left")
C = {"price": "Árfolyam", "dv20": "Napi forgalom", "rank": "Fundamentum", "rv63": "Volatilitás", "lmc": "Cégméret", "turn": "Forgalom / cégméret", "ex21": "Elmúlt 1 hónap a piachoz képest", "ex63": "Elmúlt 3 hónap a piachoz képest", "ex252": "Elmúlt 1 év a piachoz képest", "dd252": "Távolság az éves csúcstól", "max21": "Legnagyobb napi ugrás, 1 hó", "dturn": "Forgalom megugrása",
     "ni_mc": "Nyereség / cégérték", "bm": "Könyv szerinti érték / ár", "cash_mc": "Készpénz / cégérték", "lev": "Eladósodottság", "rev_g": "Bevételnövekedés", "sue_rev": "Bevételmeglepetés", "roe_q": "ROE", "cop": "Működési cash flow", "gp_a": "Bruttó nyereség / eszközök", "issue": "Részvényhígítás", "since_earn": "Napok az utolsó gyorsjelentés óta"}
def boot(x, reps=2000):
    g = x.groupby(x.index.to_period("M")).agg(["sum", "size"]).to_numpy(float); n = len(g); L = min(6, max(1, n // 4)); r = np.random.default_rng(0)
    return np.quantile([(lambda q: q[0] / q[1])(g[np.concatenate([np.arange(i, i + L) for i in r.integers(0, n - L + 1, int(np.ceil(n / L)))])[:n]].sum(0)) for _ in range(reps)], [.025, .975])
S = {"13-20 jel": (t.day < "2021") & (t.vix >= 24.5), "21-26 jel": (t.day >= "2021") & (t.vix >= 24.5), "13-20 minden": t.day < "2021", "21-26 minden": t.day >= "2021"}; rows = []
for G in (.1, .05):
    hit = t[f"first_{G}"] <= 126; t["y"] = net_returns(np.where(hit, G, t.end_126.astype(float)), 2000); t["crash"] = (~hit & (t.end_126 < -.3)).astype(float)
    if G == .1: print("mind a 10:", {n: (round(t.y[m].mean(), 4), round(t.crash[m].mean(), 3), t.day[m].nunique()) for n, m in S.items()})
    for c, nm in C.items():
        n = t.groupby("day")[c].transform("count"); r = t.groupby("day")[c].rank(method="first")  # days with at least 8 known values
        for side, p in (("3 legkisebb", r <= 3), ("3 legnagyobb", r > n - 3)):
            o = {"G": G, "kat": nm, "side": side}
            for sn, m in S.items():
                z = t[m & (n >= 8)]; q = z[p.reindex(z.index)]
                if z.day.nunique() < 40: o[sn] = np.nan; continue
                x = q.groupby("day").y.mean() - z.groupby("day").y.mean(); lo, hi = boot(x); o[sn] = x.mean(); o[sn + " ci"] = (lo, hi); o[sn + " cr"] = q.groupby("day").crash.mean().mean() - z.groupby("day").crash.mean().mean()
            rows.append(o)
w = pd.DataFrame(rows); N = list(S)
for G in (.1, .05):
    q = w[w.G == G].copy(); q["min"] = q[N].min(axis=1); q = q.sort_values("min", ascending=False); print(f"\n== +{G:.0%}: nettó változás mind a 10-hez képest (százalékpont) és a nagy bukás arányának változása; * = a 95%-os hibahatár nem tartalmazza a nullát")
    for r in q.to_dict("records"):
        if any(pd.isna(r[n]) for n in N): print(f"{r['kat']:34s} {r['side']:12s} kevés adat"); continue
        print(f"{r['kat']:34s} {r['side']:12s} " + " | ".join(f"{n}: {100*r[n]:+5.2f}{'*' if r[n+' ci'][0]*r[n+' ci'][1]>0 else ' '} ({100*r[n+' cr']:+5.1f})" for n in N) + ("  <-- mind a négy javul" if r["min"] > 0 else ""))
w2 = w[w.G == .1]; print("\nhány próba:", len(w2), "| mind a négyben javul:", int((w2[N].min(axis=1) > 0).sum()), "| mind a négyben romlik:", int((w2[N].max(axis=1) < 0).sum()))
rng = np.random.default_rng(1); hit = t["first_0.1"] <= 126; t["y"] = net_returns(np.where(hit, .1, t.end_126.astype(float)), 2000); fake = []  # how often does a meaningless category "win" in all four? persistent random number per stock
for _ in range(300):
    v = t.ticker.map(dict(zip(t.ticker.unique(), rng.random(t.ticker.nunique())))); p = v.groupby(t.day).rank() <= 3; b = t.groupby("day").y.mean(); x = t[p].groupby("day").y.mean() - b; f = t.groupby("day").vix.first() >= 24.5; e = x.index < "2021"; fake.append([x[e & f].mean(), x[~e & f].mean(), x[e].mean(), x[~e].mean()])
fake = np.array(fake); print(f"értelmetlen (véletlen) kategória mind a négyben javul: {(fake.min(1) > 0).mean():.0%} | szórása (szp.): {(100 * fake.std(0)).round(2).tolist()}")
sec = {k[1]: v[1] for k, v in joblib.load(HERE / "data" / "yahoo_cache.joblib").items() if k[0] == "sector"}; d["sector"] = d.ticker.map(sec); hit = d["first_0.1"] <= 126; d["y"] = net_returns(np.where(hit, .1, d.end_126.astype(float)), 2000); d["crash"] = ~hit & (d.end_126 < -.3)
print(f"\nágazatok (összes jelölt, ismert ágazat: {d.sector.notna().mean():.0%}), nettó / nagy bukás / papírok"); z = d.dropna(subset=["sector"]); S2 = {"13-20 jel": (z.day < "2021") & (z.vix >= 24.5), "21-26 jel": (z.day >= "2021") & (z.vix >= 24.5), "13-20 minden": z.day < "2021", "21-26 minden": z.day >= "2021"}
for g, x in z.groupby("sector"):
    print(f"{g:24s} " + " | ".join(f"{n}: {100*x.y[m.reindex(x.index)].mean():+5.1f}% {100*x.crash[m.reindex(x.index)].mean():4.1f}% ({x.ticker[m.reindex(x.index)].nunique()})" for n, m in S2.items()))
print(f"{'mind':24s} " + " | ".join(f"{n}: {100*z.y[m].mean():+5.1f}% {100*z.crash[m].mean():4.1f}%" for n, m in S2.items()))
