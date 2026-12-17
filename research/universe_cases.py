"""Minden volatilitású papír napi esetei 1998–2026 (jeles napok mind, a többi nap minden ötödik): többféle célár és futamidő -> data/universe_cases.parquet"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
from entry_study import FILL_TOL
from sim import HERE
D = HERE / "data"; A, B = pd.read_parquet(D / "prices_9813.parquet"), pd.read_parquet(D / "prices_all.parquet"); vix = pd.read_parquet(D / "macro.parquet")["^VIX"]; q = pd.read_parquet(D / "fund_scores.parquet"); Q = dict(tuple(q.sort_values("date").groupby("ticker")))
nq = pd.read_csv(D / "nasdaq.csv", keep_default_na=False); spac = set(nq.loc[nq["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"]); TM, parts = 252, []
days = vix.index; pick = pd.Series((vix >= 24.5).to_numpy() | (np.arange(len(days)) % 5 == 0), days)
for era, P, lo, hi in (("old", A, "1998-06-01", "2012-12-31"), ("new", B, "2013-01-01", "2026-12-31")):
    for tk in [t for t in P["Close"].columns if not t.startswith("^") and t not in ("SPY", "IWM") and t not in spac]:
        x = pd.DataFrame({f: P[f][tk].astype(float) for f in ("Open", "High", "Low", "Close", "Volume")}).dropna(); x = x[(x > 0).all(axis=1)]; n = len(x) - 127
        if n <= 63 or (x.Close.pct_change() > 9).any(): continue
        o, h, l, c = (x[f].to_numpy() for f in ("Open", "High", "Low", "Close")); rv = (np.log(x.Close).diff().rolling(63).std() * np.sqrt(252)).to_numpy()[:n]; dv = (x.Close * x.Volume).rolling(20).median().to_numpy()[:n]
        i = np.where((rv > .05) & (dv >= 1e6) & (x.index[:n] >= lo) & (x.index[:n] <= hi) & pick.reindex(x.index[:n]).fillna(False).to_numpy(bool))[0]
        if not len(i): continue
        pad = lambda z: np.r_[z, np.full(TM, np.nan)]; b = i + 1; e = o[b]; H, Cw = np.nan_to_num(sw(pad(h), TM)[b], nan=-1), sw(pad(c), TM)[b]; out = {"day": x.index[i], "ticker": tk, "rv": rv[i], "dv": dv[i], "mae": np.nanmin(sw(pad(l), TM)[b][:, :126], 1) / e - 1}
        hh = pd.Series(c).rolling(252, min_periods=100).max().to_numpy()[i]; out["dd"] = c[i] / hh - 1
        for g in (.05, .1, .15, .2, .3): hit = H >= (e * (1 + g) * (1 + FILL_TOL))[:, None]; out[f"f{int(g*100)}"] = np.where(hit.any(1), hit.argmax(1) + 1, 999)
        for T in (21, 63, 126, 252): out[f"e{T}"] = Cw[:, T - 1] / e - 1
        z = pd.DataFrame(out)
        if era == "new" and tk in Q: z = pd.merge_asof(z.astype({"day": "datetime64[ns]"}), Q[tk][["date", "rank"]].astype({"date": "datetime64[ns]"}), left_on="day", right_on="date", tolerance=pd.Timedelta(days=40)).drop(columns="date")
        else: z["rank"] = np.nan
        f = z.select_dtypes("float64").columns; z[f] = z[f].astype("float32"); parts.append(z.astype({"day": "datetime64[ns]"}))
d = pd.concat(parts, ignore_index=True); d["vix"] = vix.reindex(d.day).to_numpy("float32"); d["ticker"] = d.ticker.astype("category"); d.to_parquet(D / "universe_cases.parquet"); print(d.shape, d.ticker.nunique(), (d.vix >= 24.5).mean())
