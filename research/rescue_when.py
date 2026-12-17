"""Mikor érdemes pótvételt adni? A -20%-on vett második rész eredménye a pótvétel napján ismert körülmények szerint."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import io, contextlib
import numpy as np, pandas as pd
from fundamentals import days
from sim import HERE
D = HERE / "data"; M = pd.read_parquet(D / "paths.parquet"); Z = np.load(D / "paths.npz"); O, H, L, C = (Z[k].astype(float) for k in "OHLC"); T, F = 126, 1.0025; fee = lambda v: np.maximum(.0045 * v, 7.)
m = pd.read_parquet(D / "macro.parquet"); spx, vix = m["^GSPC"], m["^VIX"]; cal = {e: None for e in ("old", "new")}; E = pd.read_parquet(D / "events.parquet"); E = E[E["items"].fillna("").str.contains(r"2\.02")]; EG = {k: np.unique(days(g.filed)) for k, g in E.groupby("ticker")}
A, B = pd.read_parquet(D / "prices_9813.parquet", columns=None)["Close"], pd.read_parquet(D / "prices_all.parquet")["Close"]; IX = {}
Hn, Ln = np.nan_to_num(H[:, :T], nan=-1), np.nan_to_num(L[:, :T], nan=9); t1 = np.where((Hn >= 1.1 * F).any(1), (Hn >= 1.1 * F).argmax(1), T); rows = []
for d in (.2, .3):
    t = np.where((Ln <= (1 - d) * .9975).any(1), (Ln <= (1 - d) * .9975).argmax(1), T)
    for i in np.where(t < np.minimum(t1, T - 1))[0]:
        e, tk, day = M.era[i], M.ticker[i], M.day[i]
        if (e, tk) not in IX: IX[(e, tk)] = (A if e == "old" else B)[tk].dropna().index
        ix = IX[(e, tk)]; p0 = ix.get_loc(day) + 1; k = t[i]; dt = ix[p0 + k]; pr = min(O[i, k], 1 - d); avg = 2 / (1 + 1 / pr); h = np.where(H[i, k + 1:T] >= avg * 1.1 * F)[0]; out = (avg * 1.1 if len(h) else C[i, T - 1]) / pr - 1; v = 2000 * (1 + out)
        ev = EG.get(tk, np.array([])); g = days([dt])[0]; near = ev[(ev <= g) & (ev >= g - 4)]; s0, s1 = spx.asof(day), spx.asof(ix[p0 + k - 1] if k else day)
        rows.append(dict(i=i, d=d, era=e, ticker=tk, day=day, sig=M.vix[i] >= 24.5, net=(v - fee(v) - 2009) / 2009, ok=len(h) > 0, k=k, earn=len(near) > 0 if len(ev) and ev.min() < g else np.nan, gap=O[i, k] / (C[i, k - 1] if k else 1) - 1, mkt=s1 / s0 - 1, vix2=vix.asof(dt - pd.Timedelta(days=1)), date2=dt))
q = pd.DataFrame(rows); q["own"] = -q.d - M.beta.to_numpy()[q.i] * q.mkt; q.to_parquet(D / "rescue_cases.parquet")
P = {"98-12 jel": (q.era == "old") & q.sig, "13-20 jel": (q.era == "new") & (q.day < "2021") & q.sig, "21-26 jel": (q.era == "new") & (q.day >= "2021") & q.sig, "21-26 többi": (q.era == "new") & (q.day >= "2021") & ~q.sig}
R = {"minden pótvétel": q.net > -9, "gyorsjelentésre esett (4 napon belül)": q.earn == True, "nem gyorsjelentésre esett": q.earn == False, "nyitáskor >8%-ot zuhant (rés)": q.gap < -.08, "nem réssel esett": q.gap >= -.08, "VIX >= 24,5 a pótvételkor": q.vix2 >= 24.5, "VIX < 24,5 a pótvételkor": q.vix2 < 24.5, "VIX >= 30 a pótvételkor": q.vix2 >= 30, "a piac is esett (>5%)": q.mkt < -.05, "a piac nem esett (>-2%)": q.mkt > -.02, "főleg a piac húzta le (saját rész > -10%)": q.own > -.1, "első 21 napban": q.k < 21, "21 nap után": q.k >= 21, "63 nap után": q.k >= 63}
for d in (.2, .3):
    print(f"\nPÓTVÉTEL -{d:.0%}-nál: nettó | nyereséges | 30%+ bukás | eset/cég")
    for nm, w in R.items(): print(f"{nm:44s} " + " | ".join(f"{k}: {100*z.net.mean():+5.1f}% {100*(z.net>0).mean():3.0f}% {100*(z.net<-.3).mean():3.0f}% ({len(z)}/{z.ticker.nunique()})" if len(z := q[p & w & (q.d == d)]) >= 30 else f"{k}: {'kevés':>28}" for k, p in P.items()))
