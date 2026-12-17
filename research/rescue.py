"""Mentő vétel egy teljes számlán: N cég egy napon, a -d%-ot eső cégből ugyanannyi pótvétel a tartalékból vagy a már eladott cégek pénzéből; cél az átlagár fölött."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from entry_study import FILL_TOL
from sim import HERE
M = pd.read_parquet(HERE / "data" / "paths.parquet"); Z = np.load(HERE / "data" / "paths.npz"); O, H, L, C = (Z[k].astype(float) for k in "OHLC"); n = len(M); R = np.arange(n); F, T, A = 1 + FILL_TOL, 126, 2000.; fee = lambda v: np.maximum(.0045 * v, 7.)
S = {"98-12 jel": (M.era == "old") & (M.vix >= 24.5), "13-20 jel": (M.era == "new") & (M.day < "2021") & (M.vix >= 24.5), "21-26 jel": (M.era == "new") & (M.day >= "2021") & (M.vix >= 24.5), "21-26 többi": (M.era == "new") & (M.day >= "2021") & (M.vix < 24.5)}; S = {k: v.to_numpy() for k, v in S.items()}
Hn, Ln = np.nan_to_num(H[:, :T], nan=-1), np.nan_to_num(L[:, :T], nan=9); fd = lambda c: np.where(c.any(1), c.argmax(1), T); t1 = fd(Hn >= 1.1 * F); v1 = A * np.where(t1 < T, 1.1, C[R, T - 1]); one = v1 - fee(v1) - A - fee(A); d1 = np.minimum(t1, T - 1)
def second(d, g=.1):
    """day the stock falls d below the purchase (before its target), and the result / exit day of the doubled position"""
    t = fd(Ln <= (1 - d) * (1 - FILL_TOL)); need = t < np.minimum(t1, T - 1); tt = np.minimum(t, T - 1); pr = np.minimum(O[R, tt], 1 - d); sh = A + A / pr; avg = 2 * A / sh; later = np.arange(T)[None, :] > tt[:, None]; h = fd((Hn >= (avg * (1 + g) * F)[:, None]) & later); v = sh * np.where(h < T, avg * (1 + g), C[R, T - 1]); return need, t, v - fee(v) - 2 * (A + fee(A)), np.minimum(h, T - 1), h < T
rng = np.random.default_rng(0); K = 10; REP = 8000
def picks(m): g = [x for x in pd.Series(np.where(m)[0]).groupby(M.day.to_numpy()[m]).apply(np.array) if len(x) >= 5]; return [rng.choice(x, min(K, len(x)), replace=False) for x in (g[i] for i in rng.integers(0, len(g), REP))]
def account(b, r, S2):
    """Money result per dollar of the whole account (first parts + reserve r); reserve in the share of the account."""
    N = len(b); cap = N * (A + fee(A)) / (1 - r); cash = cap * r; res = 0.; fills = 0
    if S2 is None: return one[b].sum() / cap, 0, 0
    need, t, two, d2, ok = S2; done = np.zeros(N, bool); ev = sorted([(t[i], 1, j) for j, i in enumerate(b) if need[i]]); back = sorted((d1[i], 0, j) for j, i in enumerate(b)); q = {j: False for j in range(N)}; pend = [(x[0], x[2]) for x in back]
    for day, _, j in ev:  # money of positions sold before this day is back on the account
        for x in [x for x in pend if x[0] < day]: pend.remove(x); cash += (A + fee(A)) + (two[b[x[1]]] + (A + fee(A)) if q[x[1]] else one[b[x[1]]])
        if cash >= A + fee(A): cash -= A + fee(A); q[j] = True; fills += 1; pend = [x for x in pend if x[1] != j] + [(d2[b[j]], j)]
    return sum(two[i] if q[j] else one[i] for j, i in enumerate(b)) / cap, fills / N, sum(need[i] for i in b) / N
es = lambda z: np.sort(z)[: int(.05 * len(z))].mean()
for s, m in S.items():
    B = picks(m); base = np.array([account(b, 0, None)[0] for b in B]); print(f"\n{s}: {len(set(len(b) for b in B))and np.mean([len(b) for b in B]):.1f} cég / nap, 1 számla = az aznapi kosár + tartalék"); print(f"  mentő vétel nélkül, mind egyszerre: nettó {100*base.mean():+.2f}% | veszteséges kosár {100*(base<0).mean():.0f}% | legrosszabb 5% átlaga {100*es(base):+.1f}% | legrosszabb 1% {100*np.quantile(base,.01):+.0f}%")
    for d in (.15, .2, .25, .3):
        S2 = second(d)
        for r in (0, .25, .5):
            x = np.array([account(b, r, S2) for b in B]); y = x[:, 0]; print(f"  mentő vétel -{d:.0%}, tartalék {r:3.0%}: nettó {100*y.mean():+.2f}% (tartalékkal, mentés nélkül {100*(1-r)*base.mean():+.2f}) | veszteséges kosár {100*(y<0).mean():.0f}% | legrosszabb 5% átlaga {100*es(y):+.1f}% (mentés nélkül {100*(1-r)*es(base):+.1f}) | legrosszabb 1% {100*np.quantile(y,.01):+.0f}% | mentésre szorult {100*x[:,2].mean():.0f}%, jutott rá pénz {100*x[:,1].sum()/max(x[:,2].sum(),1e-9):.0f}%")
