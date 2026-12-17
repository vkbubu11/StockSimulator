"""Hipotézisek a maradék bukókra a nagy és erős cégek körén: belépési jelek, kiszállások, második vétel, tovább tartás (+10%, díjakkal)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from entry_study import FILL_TOL
from sim import HERE
M = pd.read_parquet(HERE / "data" / "paths.parquet"); Z = np.load(HERE / "data" / "paths.npz"); O, H, L, C = (np.nan_to_num(Z[k], nan=np.nan) for k in "OHLC"); n = len(M); R = np.arange(n); G = .10; F = 1 + FILL_TOL; T = 126
S = {"98-12 jel": (M.era == "old") & (M.vix >= 24.5), "13-20 jel": (M.era == "new") & (M.day < "2021") & (M.vix >= 24.5), "21-26 jel": (M.era == "new") & (M.day >= "2021") & (M.vix >= 24.5), "13-20 többi": (M.era == "new") & (M.day < "2021") & (M.vix < 24.5), "21-26 többi": (M.era == "new") & (M.day >= "2021") & (M.vix < 24.5)}; S = {k: v.to_numpy() for k, v in S.items()}
fee = lambda v: np.maximum(.0045 * v, 7.)
def first(cond, frm=0, to=T): c = cond[:, frm:to]; return np.where(c.any(1), c.argmax(1) + frm, to)
def net1(ret, A=2000.): v = A * (1 + ret); return (v - fee(v) - A - fee(A)) / (A + fee(A))
th = first(H >= (1 + G) * F); endT = C[R, T - 1]; hit = th < T; base = np.where(hit, G, endT - 1); yb = net1(base)
ep = {}
for era, g in M[M.vix >= 24.5].groupby("era"): u = np.sort(g.day.unique()); ep.update({(era, x): i for x, i in zip(u, np.cumsum(np.r_[True, np.diff(u) > np.timedelta64(30, "D")]))})
blk = np.array([ep.get((e, x), -1) for e, x in zip(M.era, M.day)]); mon = M.day.dt.year.to_numpy() * 12 + M.day.dt.month.to_numpy()
def ci(a, w0, w1, g, reps=1500):  # mean(a|w1) - mean(a|w0), whole crises / months resampled
    t = pd.DataFrame({"a": a * w1, "b": w1 * 1., "c": a * w0, "d": w0 * 1.}).groupby(g).sum().to_numpy(); k = np.random.default_rng(0); m = len(t); return np.nanquantile([(lambda q: q[0] / q[1] - q[2] / q[3] if q[1] else np.nan)(t[k.integers(0, m, m)].sum(0)) for _ in range(reps)], [.025, .975])
def pair(d, g, reps=1500): t = pd.DataFrame({"a": d, "b": 1.}).groupby(g).sum().to_numpy(); k = np.random.default_rng(0); m = len(t); return np.quantile([(lambda q: q[0] / q[1])(t[k.integers(0, m, m)].sum(0)) for _ in range(reps)], [.025, .975])
print("ALAP", {k: f"n {m.sum()} cég {M.ticker[m].nunique()} nettó {100*yb[m].mean():+.1f}% találat {100*hit[m].mean():.0f}% bukás {100*(base[m]<-.3).mean():.1f}% ha nem: {100*base[m&~hit].mean():+.0f}%" for k, m in S.items()})
print("\n1) BELÉPÉSI JELEK: a megtartott rész nettója az összeshez képest | nagy bukás összes->megtartott | megtartott arány")
I = {"nincs saját napi zuhanás 21 nap (<-12%)": M.minex21 > np.log(.88), "nincs saját napi zuhanás 63 nap (<-15%)": M.minex63 > np.log(.85), "saját 63 napos hozam > -20%": M.ex63 > -.2, "saját 63 napos hozam > 0": M.ex63 > 0, "saját 21 napos hozam > -10%": M.ex21 > -.1, "utolsó gyorsjelentésre nem esett >5%": ~(M.earn_move < -.05), "utolsó gyorsjelentésre nem esett >10%": ~(M.earn_move < -.1), "gyorsjelentés >= 10 nap múlva": M.next_earn >= 10, "gyorsjelentés >= 21 nap múlva": M.next_earn >= 21, "gyorsjelentés 0-30 napja volt": M.since_earn.between(0, 30), "béta < 2": M.beta < 2, "éves csúcstól < 50%": M.dd > -.5, "éves csúcstól < 60%": M.dd > -.6, "vol < 120%": M.rv < 1.2}
for nm, v in I.items():
    v = v.to_numpy(bool); o = []
    for k, m in S.items():
        if "earn" in nm or ("gyorsjel" in nm and k[:2] == "98"): o.append(f"{k}: –"); continue
        w = m & v; c = ci(yb, m, w, blk if "jel" in k else mon); o.append(f"{k}: {100*(yb[w].mean()-yb[m].mean()):+4.1f} [{100*c[0]:+.1f};{100*c[1]:+.1f}] {100*(base[m]<-.3).mean():.1f}->{100*(base[w]<-.3).mean():.1f} ({w.sum()/m.sum():.0%})")
    print(f"{nm:42s} " + " | ".join(o))
def exit_at(stop_day, px): return np.where(th <= stop_day, G, px - 1), np.minimum(th, stop_day)
X = {}
for s in (.15, .2, .25, .3, .4):
    ts = first(L <= 1 - s); X[f"stop -{s:.0%}"] = np.where(ts <= np.minimum(th, T - 1), np.minimum(O[R, np.minimum(ts, T - 1)], 1 - s) - 1, base)
for D, x in ((21, .05), (42, .05), (42, 0.01), (63, .05), (63, 0.01), (63, -.1)):
    t2 = first((H >= (1 + x) * F) | (O >= 1 + x), D); X[f"{D} nap után cél {x:+.0%}"] = np.where(th < D, G, np.where(t2 < T, np.maximum(O[R, np.minimum(t2, T - 1)], 1 + x) - 1, endT - 1))
ne = M.next_earn.to_numpy()
for k in (1, 2, 3):  # sold at the close before the 1st / 2nd / 3rd release if the target was not reached; later releases about 63 trading days apart
    de = ne + 63 * (k - 1); ok = (ne < 999) & (de - 1 >= 0) & (de - 1 < T); q = np.clip(de - 1, 0, T - 1); X[f"eladás a(z) {k}. gyorsjelentés előtt"] = np.where(ok, np.where(th <= q, G, C[R, q] - 1), base)
for T2 in (189, 252, 378, 504):
    full = np.isfinite(C[R, T2 - 1]); t2 = first(np.nan_to_num(H, nan=-1) >= (1 + G) * F, 0, T2); X[f"tartás {T2} napig"] = np.where(t2 < T2, G, np.where(full, C[R, T2 - 1] - 1, np.nan))
print("\n2) KISZÁLLÁSOK: nettó változás ugyanazokon az ügyleteken | nagy bukás | átl. veszteség ha nem éri el")
def show(nm, y, r):
    o = []
    for k, m in S.items():
        w = m & np.isfinite(y); d = y[w] - yb[w]
        if w.sum() < 200 or (k[:2] == "98" and "gyorsjel" in nm): o.append(f"{k}: –"); continue
        c = pair(d, (blk if "jel" in k else mon)[w]); z = r[w]; o.append(f"{k}: {100*d.mean():+4.1f} [{100*c[0]:+.1f};{100*c[1]:+.1f}] {100*(base[w]<-.3).mean():.1f}->{100*(z<-.3).mean():.1f} {100*z[z<0].mean():+.0f}%")
    print(f"{nm:38s} " + " | ".join(o))
for nm, r in X.items(): show(nm, net1(r), r)
print("\n3) MÁSODIK VÉTEL lejjebb (fele-fele pénz; cél az átlagár felett; hozam a teljes félretett összegre)")
def ladder(levels, g2, T2=T):
    """Equal parts: the first at the open, the others by limit orders; sell everything at +g2 over the average price; ret on the whole reserved money, 2000 USD per part."""
    A, k = 2000., len(levels) + 1; Hn, Ln = np.nan_to_num(H[:, :T2], nan=-1), np.nan_to_num(L[:, :T2], nan=9); cash, sh, cnt, avg, done = np.full(n, -A - fee(A)), np.full(n, A), np.ones(n), np.ones(n), np.zeros(n, bool); out = np.full(n, np.nan); lv = np.r_[1 - np.array(levels), -1]; nxt = np.zeros(n, int); bought = np.full(n, -1)
    for t in range(T2):
        tgt = avg * (1 + g2); sell = ~done & (Hn[:, t] >= tgt * F) & (bought < t); v = sh[sell] * tgt[sell]; out[sell] = cash[sell] + v - fee(v); done |= sell
        for _ in levels:
            p = lv[nxt]; b = ~done & (p > 0) & (Ln[:, t] <= p * (1 - FILL_TOL))
            if not b.any(): break
            pr = np.minimum(O[b, t], p[b]); q = A / pr; avg[b] = (avg[b] * sh[b] + A) / (sh[b] + q); sh[b] += q; cash[b] -= A + fee(A); nxt[b] += 1; bought[b] = t
    v = sh * C[R, T2 - 1]; out = np.where(done, out, cash + v - fee(v)); return out / (k * A), nxt, done
for lv, g2 in (((.15,), .1), ((.2,), .1), ((.3,), .1), ((.2,), .05), ((.15, .3), .1), ((.2, .4), .1), ((.2, .4), .05)):
    y, k, dn = ladder(lv, g2); nm = f"vétel {'/'.join(f'-{x:.0%}' for x in lv)}, cél +{g2:.0%}"; o = []
    for s, m in S.items(): w = m & np.isfinite(y); o.append(f"{s}: nettó {100*y[w].mean():+.1f}% (alap {100*yb[w].mean():+.1f}) siker {100*dn[w].mean():.0f}% (alap {100*hit[w].mean():.0f}) legrosszabb 1% {100*np.quantile(y[w],.01):+.0f} (alap {100*np.quantile(yb[w],.01):+.0f}) 2. vétel {100*(k[w]>0).mean():.0f}%")
    print(f"{nm:30s} " + " | ".join(o))
miss = ~hit; print("\n4) a bukók sorsa: hányan érik el mégis a +10%-ot, illetve a vételárat 126 nap után"); t10, t0 = first(np.nan_to_num(H, nan=-1) >= 1.1 * F, 0, 504), first(np.nan_to_num(H, nan=-1) >= 1.0 * F, 126, 504)
for k, m in S.items():
    w = m & miss & np.isfinite(C[:, 503]); print(f"  {k}: bukó {w.sum()} ({M.ticker[w].nunique()} cég) | +10% 189/252/378/504 napig: {[round(100*(t10[w]<q).mean()) for q in (189,252,378,504)]}% | vételár vissza: {[round(100*(t0[w]<q).mean()) for q in (189,252,378,504)]}%")
