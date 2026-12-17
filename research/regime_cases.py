import sys
sys.path.insert(0, r"C:\Users\biote\Claude Code\StockSimulator")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
from entry_study import FILL_TOL, net_returns
from sim import HERE
SP = r"C:\Users\biote\Claude Code\StockSimulator\data"
A, B = pd.read_parquet(SP + r"\prices_9813.parquet"), pd.read_parquet(HERE / "data" / "prices_all.parquet"); parts = []; TM = 252
nq = pd.read_csv(HERE / "data" / "nasdaq.csv", keep_default_na=False); spac = set(nq.loc[nq["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])
for era, P, lo, hi in (("old", A, "1998-06-01", "2012-12-31"), ("new", B, "2013-01-01", "2026-12-31")):
    for tk in [t for t in P["Close"].columns if not t.startswith("^") and t not in ("SPY", "IWM") and t not in spac]:
        x = pd.DataFrame({f: P[f][tk].astype(float) for f in ("Open", "High", "Low", "Close", "Volume")}).dropna(); x = x[(x > 0).all(axis=1)]; n = len(x) - 127
        if n <= 63 or (x.Close.pct_change() > 9).any(): continue
        o, h, c = (x[f].to_numpy() for f in ("Open", "High", "Close")); rv = (np.log(x.Close).diff().rolling(63).std() * np.sqrt(252)).to_numpy()[:n]; dv = (x.Close * x.Volume).rolling(20).median().to_numpy()[:n]
        i = np.where((rv >= .8) & (dv >= 1e6) & (x.index[:n] >= lo) & (x.index[:n] <= hi))[0]
        if not len(i): continue
        pad = lambda z: np.r_[z, np.full(TM, np.nan)]; b = i + 1; e = o[b]; H, O, Cw = sw(pad(h), TM)[b], sw(pad(o), TM)[b], sw(pad(c), TM)[b]; r = np.arange(len(i)); out = {"day": x.index[i], "ticker": tk, "rv": rv[i], "era": era}
        hit = np.nan_to_num(H, nan=-1) >= (e * 1.1 * (1 + FILL_TOL))[:, None]; f = np.where(hit.any(1), hit.argmax(1), TM)
        for T in (63, 126, 189, 252): v = np.where(f < T, .1, Cw[:, T - 1] / e - 1); v[~np.isfinite(Cw[:, T - 1]) & (f >= T)] = np.nan; out[f"t{T}"] = v if T <= 126 else np.where(np.isfinite(Cw[:, T - 1]), v, np.nan)
        L = e[:, None] * (1 + np.linspace(.1, 0, 126)[None]); q = (H[:, :126] >= L * (1 + FILL_TOL)); q[:, 1:] |= O[:, 1:126] >= L[:, 1:]; k = np.where(q.any(1), q.argmax(1), 126); kk = np.minimum(k, 125); out["decay"] = np.where(k < 126, np.maximum(np.where(kk > 0, O[r, kk], 0), L[r, kk]) / e - 1, Cw[:, 125] / e - 1)
        parts.append(pd.DataFrame(out))
d = pd.concat(parts, ignore_index=True)
import yfinance as yf
m = yf.download(["^GSPC", "^IXIC", "^VIX", "^VIX3M", "^IRX", "^TNX"], start="1996-01-01", auto_adjust=False, progress=False)["Close"].dropna(subset=["^GSPC"]).ffill(); m.to_parquet(SP + r"\macro.parquet")
v, s, nx = m["^VIX"], m["^GSPC"], m["^IXIC"]; R = pd.DataFrame({"vix": v, "vix_ma63": v / v.rolling(63).mean(), "vix_max20": v / v.rolling(20).max(), "vix_chg5": v / v.shift(5), "vix_days63": (v >= 24.5).rolling(63).mean(), "vix3m": v / m["^VIX3M"], "spx_ma200": s / s.rolling(200).mean() - 1, "ma200_slope": s.rolling(200).mean().pct_change(63),
    "spx_dd": s / s.rolling(252).max() - 1, "days_high": s.rolling(252).apply(lambda z: 251 - z.argmax(), raw=True), "spx_r252": s.pct_change(252), "spx_r21": s.pct_change(21), "spx_r5": s.pct_change(5), "ndx_ma200": nx / nx.rolling(200).mean() - 1, "irx_chg252": m["^IRX"].diff(252), "tnx_chg126": m["^TNX"].diff(126), "slope": m["^TNX"] - m["^IRX"]})
d = d.join(R, on="day"); d["y"] = net_returns(d.t126.to_numpy(float), 2000); d = d.dropna(subset=["y", "vix"]); f = d.select_dtypes("float64").columns; d[f] = d[f].astype("float32"); d.to_parquet(SP + r"\regime_cases.parquet"); print(d.shape, d.ticker.nunique())
