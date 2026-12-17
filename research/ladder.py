"""Második (harmadik) vétel lejjebb a nagy és erős cégeknél: valódi előny-e? Összevetés azonos kockázatú, részben készpénzben tartott alappal."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from entry_study import FILL_TOL
from sim import HERE
M = pd.read_parquet(HERE / "data" / "paths.parquet"); Z = np.load(HERE / "data" / "paths.npz"); O, H, L, C = (Z[k].astype(float) for k in "OHLC"); n = len(M); R = np.arange(n); F = 1 + FILL_TOL; fee = lambda v: np.maximum(.0045 * v, 7.)
S = {"98-12 jel": (M.era == "old") & (M.vix >= 24.5), "13-20 jel": (M.era == "new") & (M.day < "2021") & (M.vix >= 24.5), "21-26 jel": (M.era == "new") & (M.day >= "2021") & (M.vix >= 24.5), "21-26 többi": (M.era == "new") & (M.day >= "2021") & (M.vix < 24.5)}; S = {k: v.to_numpy() for k, v in S.items()}
def ladder(levels, g, T=126, A=2000., stop=None, want=False):
    """Equal parts of A: at the open, then by limit orders at 1-level; the whole position is sold at +g over the average price paid, otherwise at the close of day T.
    Returns money results per reserved dollar, per part: y (whole), parts bought, success, average money at work, result of the later parts alone (if sold together with the first)."""
    k = len(levels) + 1; Hn, Ln = np.nan_to_num(H[:, :T], nan=-1), np.nan_to_num(L[:, :T], nan=9); lv = np.r_[1 - np.array(levels, float), -1.]
    cost, sh, done, out, nxt, last, work, sold = np.full(n, A + fee(A)), np.full(n, A), np.zeros(n, bool), np.full(n, np.nan), np.zeros(n, int), np.full(n, -1), np.zeros(n), np.full(n, T - 1)
    raw = np.full(n, A)
    for t in range(T):
        tgt = raw / sh * (1 + g); s = ~done & (Hn[:, t] >= tgt * F) & (last < t); v = sh[s] * tgt[s]; out[s] = v - fee(v) - cost[s]; done |= s; sold[s] = t; work += np.where(done, 0, raw)
        for _ in levels:
            p = lv[nxt]; b = ~done & (p > 0) & (Ln[:, t] <= p * (1 - FILL_TOL))
            if not b.any(): break
            pr = np.minimum(O[b, t], p[b]); sh[b] += A / pr; raw[b] += A; cost[b] += A + fee(A); nxt[b] += 1; last[b] = t
    v = sh * C[R, T - 1]; out = np.where(done, out, v - fee(v) - cost); return out / (k * A), nxt, done, work / T / (k * A), sold + 1
V = {"egyben, +10%": ((), .1), "egyben, +5%": ((), .05), "2 rész -15%, +10%": ((.15,), .1), "2 rész -20%, +10%": ((.2,), .1), "2 rész -25%, +10%": ((.25,), .1), "2 rész -30%, +10%": ((.3,), .1), "2 rész -20%, +5%": ((.2,), .05), "2 rész -30%, +5%": ((.3,), .05), "3 rész -15/-30%, +10%": ((.15, .3), .1), "3 rész -20/-40%, +10%": ((.2, .4), .1), "3 rész -20/-40%, +5%": ((.2, .4), .05)}
X = {k: ladder(*v) for k, v in V.items()}; u = {}
for era in ("old", "new"): x = np.sort(M.day[(M.era == era) & (M.vix >= 24.5)].unique()); u.update({(era, a): i for a, i in zip(x, np.cumsum(np.r_[True, np.diff(x) > np.timedelta64(30, "D")]))})
ep = np.array([u.get((e, d), -1) for e, d in zip(M.era, M.day)]); rng = np.random.default_rng(0); N = 5
def baskets(m, size=N, reps=20000):  # random baskets of companies bought on one day; the same picks for every rule
    g = [x for x in pd.Series(np.where(m)[0]).groupby(M.day.to_numpy()[m]).apply(np.array) if len(x) >= size]; return np.array([rng.choice(g[rng.integers(len(g))], size, replace=False) for _ in range(reps)])
for s, m in S.items():
    B = baskets(m); b0 = X["egyben, +10%"][0][B].mean(1); print(f"\n{s}: ügylet {m.sum()}, cég {M.ticker[m].nunique()} | {N} cég egy napon vett kosara; minden a TELJES félretett pénzre")
    for k, (y, p, dn, w, sd) in X.items():
        q = y[B].mean(1); es = lambda z: np.sort(z)[: int(.05 * len(z))].mean(); f = min(1., es(q) / es(b0)) if es(q) < 0 else 0.; fails = m & ~dn
        print(f"  {k:24s} siker {100*dn[m].mean():5.1f}% | nettó {100*y[m].mean():+5.2f}% | ha nem sikerül {100*y[fails].mean() if fails.any() else np.nan:+4.0f}% | kosár: legrosszabb 5% átlaga {100*es(q):+5.1f}% | ugyanekkora kockázatú 'egyben' {100*f*b0.mean():+5.2f}% -> előny {100*(q.mean()-f*b0.mean()):+5.2f} | munkában lévő pénz {100*w[m].mean():3.0f}% | további rész kellett {100*(p[m]>0).mean():3.0f}%")
print("\nA második vétel önmagában (-20%-on vett rész, a közös eladásig): nettó hozam")
y1, p1, d1, *_ = X["2 rész -20%, +10%"]; T = 126
for s, m in S.items():
    r = []; i = np.where(m & (p1 > 0))[0]
    for j in i:
        t = np.argmax(L[j, :T] <= .8 * (1 - FILL_TOL)); pr = min(O[j, t], .8); avg = 2 / (1 + 1 / pr); h = np.where(H[j, t + 1:T] >= avg * 1.1 * F)[0]; r.append((avg * 1.1 if len(h) else C[j, T - 1]) / pr - 1)
    r = np.array(r); v = 2000 * (1 + r); net = (v - fee(v) - 2009) / 2009; g = pd.DataFrame({"a": net, "b": 1.}).groupby(ep[i] if "jel" in s else M.day.dt.to_period("M").astype(str).to_numpy()[i]).sum().to_numpy(); c = np.quantile([(lambda q: q[0] / q[1])(g[rng.integers(0, len(g), len(g))].sum(0)) for _ in range(3000)], [.025, .975]); print(f"  {s}: {len(i)} eset ({M.ticker[i].nunique()} cég), nettó {100*net.mean():+.1f}% [{100*c[0]:+.1f};{100*c[1]:+.1f}], nyereséges {100*(net>0).mean():.0f}%")
