import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from crash_eval import *
u = d[(d.rv63 >= .8) & (d["rank"] >= .3)].copy(); late = u.day >= "2021"
print("flag | 2013-20: share, net flagged vs rest, crash flagged vs rest | 2021-26 same  (stocks flagged)")
F = {"NT late filing 12m": u.ev_nt > 0, "8-K 3.01 listing warning 12m": u.ev_delist > 0, "8-K 4.02 restatement 12m": u.ev_restate > 0, "8-K 4.01 auditor change 12m": u.ev_auditor > 0, "8-K 3.02 unregistered sale 12m": u.ev_unreg > 0,
     "424B offering 6m": u.ev_offer > 0, "2+ offerings 6m": u.ev_offer > 1, "S-1/S-3 12m": u.ev_shelf > 0, "3+ exec changes 6m": u.ev_execs > 2, "reverse split 3y": u.rsplit3y > 0, "any hard flag (NT/3.01/4.02)": (u.ev_nt > 0) | (u.ev_delist > 0) | (u.ev_restate > 0),
     "price < 5 USD": u.lprice < np.log(5), "earnings 75+ days ago": u.since_earn > 75}
for k, m in F.items():
    o = []
    for p in (~late, late):
        a, b = u[p & m], u[p & ~m]; mo = a.day.dt.to_period("M").nunique(); o.append(f"{(p & m).sum() / p.sum():.3f} net {a.y.mean():+.4f} vs {b.y.mean():+.4f} crash {a.crash.mean():.3f} vs {b.crash.mean():.3f} (n {a.ticker.nunique()})")
    print(f"{k:32s} | " + " | ".join(o))
# diversification: random baskets from actual signal days, 2021-26; equal money; net of fees at 2000 USD per position
g = np.random.default_rng(1); s = u[late & (u.vix >= 24.5)]; G = [x[["y", "rv63", "ticker"]].to_numpy(object) for _, x in s.groupby("day")]; G = [x for x in G if len(x) >= 10]; D = [k for k, x in s.groupby("day") if len(x) >= 10]; mons = pd.Series(D).dt.to_period("M"); um = mons.unique()
print("\nsignal days with >=10 candidates:", len(G), "months", len(um))
def q(x, nm): x = np.array(x); print(f"{nm:44s} mean {x.mean():+.3f} loss prob {(x < 0).mean():.2f} worst 5% {np.quantile(x, .05):+.3f} worst 1% {np.quantile(x, .01):+.3f}")
for n in (1, 3, 5, 10, 20):
    r, iv = [], []
    for _ in range(20000):
        x = G[g.integers(len(G))]; i = g.choice(len(x), min(n, len(x)), replace=False); y = x[i, 0].astype(float); w = 1 / x[i, 1].astype(float); r.append(y.mean()); iv.append((y * w).sum() / w.sum())
    q(r, f"{n} stocks, one day"); 
    if n >= 5: q(iv, f"{n} stocks, one day, inverse-vol weights")
for n, k in ((10, 2), (10, 5), (20, 4), (20, 10)):
    r = []
    for _ in range(20000):
        y = []
        for m in g.choice(len(um), k, replace=False):
            c = np.where((mons == um[m]).to_numpy())[0]; x = G[g.choice(c)]; y += list(x[g.choice(len(x), min(n // k, len(x)), replace=False), 0])
        r.append(np.mean(np.array(y, float)))
    q(r, f"{n} stocks spread over {k} different months")
b = s.groupby(s.day.dt.to_period("M")).agg(net=("y", "mean"), crash=("crash", "mean"), n=("y", "size")); print("\nworst signal months:", b.sort_values("net").head(6).round(3).to_string()); print("share of signal months with negative mean:", round((b.net < 0).mean(), 2), "of", len(b))
