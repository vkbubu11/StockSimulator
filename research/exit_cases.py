import sys
sys.path.insert(0, r"C:\Users\biote\Claude Code\StockSimulator")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
from entry_study import FILL_TOL
from sim import HERE
SP = r"C:\Users\biote\Claude Code\StockSimulator\data"
P = pd.read_parquet(HERE / "data" / "prices_all.parquet"); q = pd.read_parquet(HERE / "data" / "fund_scores.parquet"); vix = P["Close"]["^VIX"].ffill()
DS, XS = (5, 10, 21, 42, 63), (.05, .03, .01, -.05, -.10, -.20); parts = []; TM = 252
def sell(o, h, e, lv, frm, to):
    """first day in [frm, to) the limit lv (n x days or scalar) fills; returns (day or to, price ratio)"""
    L = e[:, None] * (1 + lv); hit = h[:, frm:to] >= L * (1 + FILL_TOL); opn = o[:, frm:to] >= L; f = hit | opn; k = np.where(f.any(1), f.argmax(1), to - frm); r = np.arange(len(e)); kk = np.minimum(k, to - frm - 1)
    lvk = np.broadcast_to(L, hit.shape)[r, kk]; px = np.maximum(o[r, frm + kk], lvk) if frm else np.where((kk > 0) & (o[r, kk] >= lvk), o[r, kk], lvk)
    return k + frm, px / e - 1
for tk, g in q.groupby("ticker"):
    x = pd.DataFrame({f: P[f][tk].astype(float) for f in ("Open", "High", "Low", "Close", "Volume")}).dropna(); N = len(x); n = N - 127
    if n <= 63: continue
    o, h, c = (x[f].to_numpy() for f in ("Open", "High", "Close")); rv = (np.log(x.Close).diff().rolling(63).std() * np.sqrt(252)).to_numpy()[:n]; dv = (x.Close * x.Volume).rolling(20).median().to_numpy()[:n]
    g = g.sort_values("date"); gd = g.date.to_numpy().astype("datetime64[ns]"); di = x.index.to_numpy().astype("datetime64[ns]"); k = np.searchsorted(gd, di[:n], side="right") - 1
    rk = np.where(k >= 0, g["rank"].to_numpy()[np.maximum(k, 0)], np.nan); rk[(k < 0) | (di[:n] - gd[np.maximum(k, 0)] > np.timedelta64(40, "D"))] = np.nan
    i = np.where((rv >= .5) & (dv >= 1e6) & (rk >= .3))[0]
    if not len(i): continue
    pad = lambda z: np.r_[z, np.full(TM, np.nan)]; b = i + 1; e = o[b]; H, O, Cw = sw(pad(h), TM)[b], sw(pad(o), TM)[b], sw(pad(c), TM)[b]; r = np.arange(len(i))
    out = {"day": x.index[i], "ticker": tk, "rv": rv[i], "rank": rk[i]}
    d0, p0 = sell(O, H, e, .1, 0, 126); p0 = np.where(d0 < 126, .1, np.nan); end = Cw[:, 125] / e - 1
    def rec(nm, day, ret): out[nm] = ret; out[nm + "|d"] = day + 1
    rec("base", np.minimum(d0, 125), np.where(d0 < 126, .1, end))
    for D in DS:
        for X in XS:
            d1, p1 = sell(O, H, e, X, D, 126); early = d0 < D; ret = np.where(early, .1, np.where(d1 < 126, p1, end)); rec(f"after{D}->{X:+.0%}", np.where(early, d0, np.minimum(d1, 125)), ret)
    for nm, a, z in (("decay 10->0", .1, 0.), ("decay 10->-10", .1, -.1), ("decay 10->-30", .1, -.3)):
        d1, p1 = sell(O, H, e, np.linspace(a, z, 126)[None, :], 0, 126); rec(nm, np.minimum(d1, 125), np.where(d1 < 126, p1, end))
    full = np.isfinite(Cw[:, 251])
    for T in (189, 252):
        d1, _ = sell(O, np.nan_to_num(H, nan=-1), e, .1, 0, T); v = np.where(d1 < T, .1, Cw[:, T - 1] / e - 1); v[~full] = np.nan; rec(f"hold{T}", np.minimum(d1, T - 1), v)
    parts.append(pd.DataFrame(out))
d = pd.concat(parts, ignore_index=True); d["vix"] = vix.reindex(d.day).to_numpy(); f = d.select_dtypes("float64").columns; d[f] = d[f].astype("float32"); d.to_parquet(SP + r"\exit_cases.parquet"); print(d.shape)
