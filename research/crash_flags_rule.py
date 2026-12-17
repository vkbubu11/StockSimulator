import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from crash_eval import *
u = d[(d.rv63 >= .8) & (d["rank"] >= .3)].copy(); L = (u.day >= "2021").to_numpy(); sig = (u.vix >= 24.5).to_numpy(); Y = u.y.to_numpy(); C = u.crash.to_numpy(float); mo = u.day.dt.to_period("M").astype(str).to_numpy()
F = {"nt": u.ev_nt > 0, "delist": u.ev_delist > 0, "restate": u.ev_restate > 0, "auditor": u.ev_auditor > 0, "unreg": u.ev_unreg > 0, "offer": u.ev_offer > 0, "shelf": u.ev_shelf > 0, "execs": u.ev_execs > 2, "rsplit": u.rsplit3y > 0, "price5": u.lprice < np.log(5)}
F = {k: v.to_numpy() for k, v in F.items()}
early = (u.day < "2020-07").to_numpy(); ratio = {k: C[early & v].mean() / C[early & ~v].mean() for k, v in F.items()}; print("crash ratio flagged/rest, 2013-2020:", {k: round(v, 2) for k, v in ratio.items()})
pick = [k for k, v in ratio.items() if v >= 1.5]; print("picked:", pick); veto = np.any([F[k] for k in pick], axis=0)
def ci(y, a, b, reps=3000):
    t = pd.DataFrame({"a": y * a, "b": a * 1., "c": y * b, "e": b * 1.}).groupby(mo).sum().to_numpy(); t = t[t[:, 3] > 0]; n = len(t); k = min(6, max(1, n // 4)); g = np.random.default_rng(0); f = lambda z: z[0] / z[1] - z[2] / z[3]
    b_ = [f(t[np.concatenate([np.arange(i, i + k) for i in g.integers(0, n - k + 1, int(np.ceil(n / k)))])[:n]].sum(0)) for _ in range(reps)]; return f"{f(t.sum(0)):+.4f} [{np.nanquantile(b_,.025):+.4f},{np.nanquantile(b_,.975):+.4f}]"
V = {"picked rule": veto, "SEC flags only (nt/delist/restate)": F["nt"] | F["delist"] | F["restate"], "nt only": F["nt"]}
for nm, v in V.items():
    for lab, m in (("2013-20 all", ~L), ("2013-20 signal", ~L & sig), ("2021-26 all", L), ("2021-26 signal", L & sig)):
        k = m & ~v; x = m & v
        print(f"{nm:34s} {lab:15s} flagged {x.sum()/m.sum():.2f} net {Y[m].mean():+.4f} -> {Y[k].mean():+.4f} (flagged {Y[x].mean():+.4f}) change {ci(Y, k, m)} crash {C[m].mean():.3f} -> {C[k].mean():.3f} flagged {C[x].mean():.3f} diff {ci(C, x, k)} miss {u.miss[m].mean():.3f}->{u.miss[k].mean():.3f}")
r = u.groupby("day")["rank"].rank(ascending=False, method="first").to_numpy(); u2 = u[~veto]; r2 = u2.groupby("day")["rank"].rank(ascending=False, method="first").to_numpy(); L2, s2 = (u2.day >= "2021").to_numpy(), (u2.vix >= 24.5).to_numpy()
for top in (10, 25): print(f"top{top} of list 2021-26: all {Y[L&(r<=top)].mean():+.4f} -> {u2.y.to_numpy()[L2&(r2<=top)].mean():+.4f} | signal {Y[L&sig&(r<=top)].mean():+.4f} -> {u2.y.to_numpy()[L2&s2&(r2<=top)].mean():+.4f} | crash all {C[L&(r<=top)].mean():.3f} -> {u2.crash.to_numpy()[L2&(r2<=top)].mean():.3f}")
# how much of the crash variation is WHEN (month) and how much is WHICH stock
z = u[L]; p = z.crash.mean(); mm = z.groupby(z.day.dt.to_period("M")).crash.transform("mean"); print("share of crash variance explained by the month alone:", round(((mm - p) ** 2).mean() / (p * (1 - p)), 3), "| crash rate by entry month: min/median/max", z.groupby(z.day.dt.to_period("M")).crash.mean().quantile([0, .5, 1]).round(3).tolist())
print("AUC of crash from the month average (hindsight):", round(roc_auc_score(z.crash, mm), 3))
