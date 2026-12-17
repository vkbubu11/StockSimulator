"""A -20%-os döntés: pótvétel, ha tart a pánik; a többi cégnél tartás vagy eladás. Ügyletenként és teljes számlán, válságonkénti hibahatárral."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from sim import HERE
D = HERE / "data"; M = pd.read_parquet(D / "paths.parquet"); Z = np.load(D / "paths.npz"); O, H, L, C = (Z[k].astype(float) for k in "OHLC"); q = pd.read_parquet(D / "rescue_cases.parquet"); q = q[q.d == .2].set_index("i"); n = len(M); R = np.arange(n); T, F, A = 126, 1.0025, 2000.; fee = lambda v: np.maximum(.0045 * v, 7.); U = A + fee(A)
S = {"98-12 jel": (M.era == "old") & (M.vix >= 24.5), "13-20 jel": (M.era == "new") & (M.day < "2021") & (M.vix >= 24.5), "21-26 jel": (M.era == "new") & (M.day >= "2021") & (M.vix >= 24.5), "21-26 többi": (M.era == "new") & (M.day >= "2021") & (M.vix < 24.5)}; S = {k: v.to_numpy() for k, v in S.items()}
Hn, Ln = np.nan_to_num(H[:, :T], nan=-1), np.nan_to_num(L[:, :T], nan=9); fd = lambda c: np.where(c.any(1), c.argmax(1), T); t1 = fd(Hn >= 1.1 * F); v = A * np.where(t1 < T, 1.1, C[R, T - 1]); one = v - fee(v) - U; d1 = np.minimum(t1, T - 1); hit1 = t1 < T
t = fd(Ln <= .8 * .9975); need = np.zeros(n, bool); need[q.index] = True; tt = np.minimum(t, T - 1); pr = np.minimum(O[R, tt], .8); sh = A + A / pr; avg = 2 * A / sh; h = fd((Hn >= (avg * 1.1 * F)[:, None]) & (np.arange(T)[None] > tt[:, None])); v2 = sh * np.where(h < T, avg * 1.1, C[R, T - 1]); two = v2 - fee(v2) - 2 * U; d2 = np.minimum(h, T - 1)
nxt = np.nan_to_num(O[R, np.minimum(tt + 1, T - 1)], nan=.8); sv = A * nxt; cut = sv - fee(sv) - U  # sold at the next open after the -20% day
f = lambda c: pd.Series(q[c], index=range(n)) if False else q[c].reindex(R); vx, mk, own = f("vix2").to_numpy(), f("mkt").to_numpy(), f("own").to_numpy()
panic = need & (vx >= 24.5); calm = need & (vx < 24.5); market = need & (mk < -.02)
print("MEGNEVEZHETŐ-E A BUKÓ -20%-NÁL? (az első vétel sorsa a 126. napig)")
for s, m in S.items():
    o = []
    for nm, w in (("mind", need), ("tart a pánik", panic), ("nincs pánik", calm), ("a piac is esett >2%", market), ("a piac nem esett", need & ~market), ("nincs pánik ÉS a piac nem esett", calm & ~market)):
        k = m & w; o.append(f"{nm}: eléri {100*hit1[k].mean():.0f}%, tőle -30%+ {100*(C[k, T-1][~hit1[k]] < .7).sum()/k.sum():.0f}% ({k.sum()})" if k.sum() > 20 else f"{nm}: kevés")
    k = m & need; print(f"{s}: " + " | ".join(o) + f" | AUC a bukásra: VIX {roc_auc_score(~hit1[k], -vx[k]):.2f}, piac {roc_auc_score(~hit1[k], mk[k]):.2f}")
u = {}
for era in ("old", "new"): x = np.sort(M.day[(M.era == era) & (M.vix >= 24.5)].unique()); u.update({(era, a): i for a, i in zip(x, np.cumsum(np.r_[True, np.diff(x) > np.timedelta64(30, "D")]))})
block = np.where(M.vix >= 24.5, [u.get((e, d), 0) for e, d in zip(M.era, M.day)], M.day.dt.year * 12 + M.day.dt.month)
rng = np.random.default_rng(0); rules = {"alap: nincs pótvétel": (np.zeros(n, bool), None), "pótvétel mindig": (need, None), "pótvétel, ha VIX >= 24,5": (panic, None), "pótvétel, ha VIX >= 24,5 és a piac is esett": (panic & market, None), "pótvétel, ha VIX >= 24,5; a többi eladva": (panic, calm), "a nyugodt piacon esők eladva, pótvétel nincs": (np.zeros(n, bool), calm)}
def acc(b, add, sell, r):
    cap = len(b) * U / (1 - r); cash = cap * r; res, day = {j: one[j] for j in b}, {j: d1[j] for j in b}; back = set()
    for j in sorted((j for j in b if need[j]), key=lambda j: t[j]):
        for x in b:
            if x not in back and x != j and day[x] < t[j]: back.add(x); cash += res[x] + (2 if res[x] == two[x] and add[x] else 1) * U
        if add[j] and cash >= U: cash -= U; res[j], day[j] = two[j], d2[j]
        elif sell is not None and sell[j]: res[j], day[j] = cut[j], min(t[j] + 1, T - 1)
    return sum(res.values()) / cap
es = lambda z: np.sort(z)[: max(1, int(.05 * len(z)))].mean()
for s, m in S.items():
    g = pd.Series(np.where(m)[0]).groupby(M.day.to_numpy()[m]).apply(np.array); g = [x for x in g if len(x) >= 3]; B = [rng.choice(x, min(10, len(x)), replace=False) for x in (g[i] for i in rng.integers(0, len(g), 6000))]; bl = np.array([block[b[0]] for b in B]); ref = None; print(f"\n{s}: teljes számla, naponta legfeljebb 10 cég ({len(g)} nap)")
    for r in (0, .25):
        for nm, (add, sell) in rules.items():
            if r and nm[:4] != "alap" and "ha VIX >= 24,5" != nm[10:]: continue
            y = np.array([acc(b, add, sell, r) for b in B]); ref = y if ref is None else ref; dd = pd.DataFrame({"a": y - ref, "b": 1.}).groupby(bl).sum().to_numpy(); c = np.quantile([(lambda z: z[0] / z[1])(dd[rng.integers(0, len(dd), len(dd))].sum(0)) for _ in range(2000)], [.025, .975])
            print(f"  tartalék {r:3.0%} {nm:46s} nettó {100*y.mean():+5.2f}% ({100*(y-ref).mean():+.2f} [{100*c[0]:+.2f};{100*c[1]:+.2f}]) | veszteséges {100*(y<0).mean():2.0f}% | legrosszabb 5% átlaga {100*es(y):+5.1f}% | legrosszabb 1% {100*np.quantile(y,.01):+4.0f}%")
print("\nÜgyletenként: sikertelen arány alap -> a szabállyal (pótvétel csak pánikban)")
for s, m in S.items(): ok = np.where(panic, h < T, hit1); print(f"  {s}: {100*(~hit1[m]).mean():.1f}% -> {100*(~ok[m]).mean():.1f}%; pótvétel kell {100*panic[m].mean():.0f}%")
