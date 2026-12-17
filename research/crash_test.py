import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from crash_eval import *
tr, te = d[d.day < "2020-07"], d[d.day >= "2021"]
W = ("crash", "CHS distress", "logit")
u, P = run(tr, te, "train 2013-20 TEST 2021-26", only={W, ("crash", "vol+score", "logit"), ("miss", "CHS distress", "logit"), ("miss", "price/skew", "logit"), ("crash", "price/skew", "logit"), ("crash", "events only", "gbm"), ("crash", "everything", "gbm")})
s = P[W]; r = pd.Series(s, u.index).groupby(u.day).rank(pct=True).to_numpy(); sig = (u.vix >= 24.5).to_numpy(); mo = u.day.dt.to_period("M").astype(str).to_numpy()
def boot(y, a, b, mo, reps=2000):
    t = pd.DataFrame({"a": y * a, "b": a * 1., "c": y * b, "e": b * 1.}).groupby(mo).sum().to_numpy(); n = len(t); k = min(6, n // 4); g = np.random.default_rng(0); f = lambda z: z[0] / z[1] - z[2] / z[3]
    return np.quantile([f(t[np.concatenate([np.arange(i, i + k) for i in g.integers(0, n - k + 1, int(np.ceil(n / k)))])[:n]].sum(0)) for _ in range(reps)], [.025, .975]).round(4)
yv = u.y.to_numpy(); ret = np.where(u.miss, u.end_126, .1)
print("\nwinner: quintiles of predicted crash risk within the day (low -> high)")
for lab, m in (("all", np.ones(len(u), bool)), ("signal", sig)):
    b = np.minimum((r * 5).astype(int), 4)
    for k in range(5):
        z = m & (b == k); print(f"{lab:6s} Q{k+1}: net {yv[z].mean():+.4f} miss {u.miss[z].mean():.3f} crash {u.crash[z].mean():.3f} avg loss {u.end_126[z & u.miss.to_numpy()].mean():+.3f} stocks {u.ticker[z].nunique()}")
    for c in (.9, .8, .7, .6, .5):
        z = m & (r <= c); print(f"{lab:6s} drop riskiest {1-c:.0%}: net {yv[m].mean():+.4f} -> {yv[z].mean():+.4f} CI of change {boot(yv, z, m, mo)} miss {u.miss[z].mean():.3f} crash {u.crash[z].mean():.3f} avg loss {u.end_126[z & u.miss.to_numpy()].mean():+.3f}")
for y in range(2021, 2027):
    z = (u.day.dt.year == y).to_numpy(); k = z & (r <= .7); print(y, f"net {yv[z].mean():+.4f} -> {yv[k].mean():+.4f} crash {u.crash[z].mean():.3f} -> {u.crash[k].mean():.3f}")
m = model("logit").fit(tr[SETS["CHS distress"]], tr.crash); print("coef (standardised):", dict(zip(SETS["CHS distress"], m[-1].coef_[0].round(2))))
# order of the list: top 10 by score (today), by low crash risk
for nm, o in (("score (today)", u["rank"].to_numpy()), ("low crash risk", -s)):
    k = pd.Series(o, u.index).groupby(u.day).rank(ascending=False, method="first").to_numpy()
    for top in (10, 25): print(f"top{top} {nm}: all net {yv[k<=top].mean():+.4f} crash {u.crash[k<=top].mean():.3f} | signal net {yv[(k<=top)&sig].mean():+.4f} crash {u.crash[(k<=top)&sig].mean():.3f}")
# same model without the score filter (whole vol>=80% universe)
v = te[te.rv63 >= .8]; q = pd.Series(m.predict_proba(v[SETS["CHS distress"]])[:, 1], v.index).groupby(v.day).rank(pct=True); print("no score filter:", f"net {v.y.mean():+.4f} crash {v.crash.mean():.3f}; safest 30% by crash model net {v.y[q<=.3].mean():+.4f} crash {v.crash[q<=.3].mean():.3f}; rank>=.3 net {v.y[v['rank']>=.3].mean():+.4f} crash {v.crash[v['rank']>=.3].mean():.3f} share {(v['rank']>=.3).mean():.2f}")
