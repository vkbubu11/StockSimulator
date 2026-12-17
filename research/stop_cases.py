import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
from entry_study import FILL_TOL
from sim import HERE
P = pd.read_parquet(HERE / "data" / "prices_all.parquet"); q = pd.read_parquet(HERE / "data" / "fund_scores.parquet"); vix = P["Close"]["^VIX"].ffill()
T = 126; FIX = (.05, .08, .1, .15, .2, .25, .3, .4, .5, .6); VOLK = (1, 1.5, 2, 3); parts = []
for tk, g in q.groupby("ticker"):
    x = pd.DataFrame({f: P[f][tk].astype(float) for f in ("Open", "High", "Low", "Close", "Volume")}).dropna()
    n = len(x) - T - 1
    if n <= 63: continue
    o, h, l, c = (x[f].to_numpy() for f in ("Open", "High", "Low", "Close"))
    rv = (np.log(x.Close).diff().rolling(63).std() * np.sqrt(252)).to_numpy()[:n]; dv = (x.Close * x.Volume).rolling(20).median().to_numpy()[:n]
    g = g.sort_values("date"); gd = g.date.to_numpy().astype("datetime64[ns]"); di = x.index.to_numpy().astype("datetime64[ns]")
    k = np.searchsorted(gd, di[:n], side="right") - 1; rk = np.where(k >= 0, g["rank"].to_numpy()[np.maximum(k, 0)], np.nan)
    rk[(k < 0) | (di[:n] - gd[np.maximum(k, 0)] > np.timedelta64(40, "D"))] = np.nan
    i = np.where((rv >= .8) & (dv >= 1e6) & (rk >= .3))[0]
    if not len(i): continue
    b = i + 1; e = o[b]; Hw, Lw, Ow = sw(h, T)[b], sw(l, T)[b], sw(o, T)[b]; end = c[b + T - 1] / e - 1
    # first month-end in the holding period at which the company has become weak -> sold at the next open
    weak = np.zeros(len(x), bool); wk = g.date[g["rank"] < .3].to_numpy().astype("datetime64[ns]"); pos = np.searchsorted(di, wk); pos = pos[(pos + 1) < len(x)]; weak[pos + 1] = True
    Ww = sw(weak, T)[b]; fw = np.where(Ww[:, 1:].any(1), Ww[:, 1:].argmax(1) + 1, T)
    out = {"day": x.index[i], "ticker": tk, "rv": rv[i], "rank": rk[i], "mae": Lw.min(1) / e - 1}
    r = np.arange(len(i))
    for gain in (.05, .1):
        hit = Hw >= (e * (1 + gain) * (1 + FILL_TOL))[:, None]; fh = np.where(hit.any(1), hit.argmax(1), T)
        out[f"{gain}|none"] = np.where(fh < T, gain, end); out[f"{gain}|none|d"] = np.minimum(fh + 1, T)
        w = fw < fh; out[f"{gain}|weak"] = np.where(w, Ow[r, np.minimum(fw, T - 1)] / e - 1, out[f"{gain}|none"]); out[f"{gain}|weak|d"] = np.minimum(np.minimum(fw, fh) + 1, T)
        for nm, s in [(f"fix{int(a * 100)}", np.full(len(i), a)) for a in FIX] + [(f"vol{a}", np.minimum(a * rv[i] * np.sqrt(21 / 252), .9)) for a in VOLK]:
            lv = e * (1 - s); st = Lw <= lv[:, None]; fs = np.where(st.any(1), st.argmax(1), T); stop = fs <= np.minimum(fh, T - 1)  # same day: the stop counts first
            px = np.minimum(Ow[r, np.minimum(fs, T - 1)], lv) / e - 1; out[f"{gain}|{nm}"] = np.where(stop, px, out[f"{gain}|none"]); out[f"{gain}|{nm}|s"] = stop
            out[f"{gain}|{nm}|d"] = np.minimum(np.minimum(fs, fh) + 1, T)
            both = (fs == fh) & (fs < T); out[f"{gain}|{nm}|tie"] = both
    parts.append(pd.DataFrame(out))
d = pd.concat(parts, ignore_index=True); d["vix"] = vix.reindex(d.day).to_numpy(); f = d.select_dtypes("float64").columns; d[f] = d[f].astype("float32")
d.to_parquet(HERE / "data" / "stop_cases.parquet"); print(d.shape, d.ticker.nunique())
