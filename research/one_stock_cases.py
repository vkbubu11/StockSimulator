"""Egyetlen cég, +10%-ig tartva: minden NASDAQ-cég minden 5. napja + minden jeles nap (nincs vol-szűrés) -> data/one_cases.parquet
t10 = hányadik napon érte el a +10%-ot (0 = 756 napon belül, ill. az adat végéig nem), seen = hány nap látszik, mae = legnagyobb esés addig, r126/r252/r504 = záró hozam.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from fundamental_study import panel, FUND_FILE
from fundamentals import split_cum
from sim import HERE
D, TM, TOL = HERE / "data", 756, .0025
A, B = pd.read_parquet(D / "prices_9813.parquet"), pd.read_parquet(D / "prices_all.parquet"); m = pd.read_parquet(D / "macro.parquet"); vix, spx = m["^VIX"].ffill(), m["^GSPC"].ffill()
nq = pd.read_csv(D / "nasdaq.csv", keep_default_na=False); spac = set(nq.loc[nq["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])
pf = D / "fund_panel.parquet"
if not pf.exists(): panel(pd.read_parquet(FUND_FILE), B).to_parquet(pf)
FP = pd.read_parquet(pf); FP["date"] = FP["date"].astype("datetime64[ns]"); FG = dict(list(FP.groupby("ticker")))
days = B.index.union(A.index); fear = vix.reindex(days).ffill() >= 24.5; pick = set(days[::5]) | set(days[fear]); out = []
for era, P in (("old", A), ("new", B)):
    for tk in P["Close"].columns:
        if tk.startswith("^") or tk in spac or tk in ("SPY", "IWM") or (era == "new" and tk not in FG): continue
        x = pd.DataFrame({f: P[f][tk].astype(float) for f in ("Open", "High", "Low", "Close", "Volume")}).dropna(); x = x[(x > 0).all(axis=1)]
        if len(x) < 300 or (x.Close.pct_change() > 9).any(): continue
        lr = np.log(x.Close).diff(); mk = np.log(spx).diff().reindex(x.index).fillna(0); r = lambda n: lr.rolling(n).sum()
        beta = (lr.rolling(252, min_periods=120).cov(mk) / mk.rolling(252, min_periods=120).var()).clip(0, 4); ex = lr - beta.shift(1) * mk
        f = pd.DataFrame({"rv21": lr.rolling(21).std(), "rv63": lr.rolling(63).std(), "rv252": lr.rolling(252, min_periods=200).std(), "iv252": ex.rolling(252, min_periods=120).std()}) * np.sqrt(252)
        f["dv"] = (x.Close * x.Volume).rolling(20).median(); f["beta"] = beta; f["dd"] = x.Close / x.Close.rolling(252, min_periods=120).max() - 1
        for n in (5, 21, 63, 126, 252): f[f"ret{n}"] = r(n)
        f["ret756"] = np.log(x.Close).diff(756); f["ex63"] = ex.rolling(63).sum(); f["age"] = np.arange(len(x)); f["sma200"] = x.Close / x.Close.rolling(200).mean() - 1; f["minex252"] = ex.rolling(252, min_periods=120).min(); f["px"] = x.Close
        ok = x.index.isin(pick) & f.rv63.notna().to_numpy() & (f.dv >= 1e6).to_numpy() & f.beta.notna().to_numpy()
        ok &= (x.index >= "1998-06-01") & (x.index < "2013-01-01") if era == "old" else x.index >= "2013-01-01"
        i = np.flatnonzero(ok); i = i[i + 2 < len(x)]
        if not len(i): continue
        o, h, l, c = (x[k].to_numpy() for k in ("Open", "High", "Low", "Close")); n = len(x); e = o[i + 1]
        pad = lambda z: np.r_[z, np.full(TM, np.nan)]; ix = i[:, None] + 1 + np.arange(TM)
        H, L, C = pad(h)[ix] / e[:, None], pad(l)[ix] / e[:, None], pad(c)[ix] / e[:, None]
        hit = H >= 1.1 * (1 + TOL); any_ = hit.any(1); t = np.where(any_, hit.argmax(1) + 1, 0); run = np.fmin.accumulate(L, 1); seen = np.minimum(n - i - 1, TM)
        g = f.iloc[i].reset_index(names="day").assign(ticker=tk, era=era, t10=t, seen=seen, mae=run[np.arange(len(i)), np.where(any_, t - 1, seen - 1)] - 1)
        for k in (126, 252, 504, 756): g[f"r{k}"] = C[:, k - 1] - 1
        if era == "new": g = pd.merge_asof(g.astype({"day": "datetime64[ns]"}), FG[tk].sort_values("date").drop(columns=["ticker", "vol", "dv", "r63", "r126", "x63", "x126"], errors="ignore"), left_on="day", right_on="date", tolerance=pd.Timedelta(days=40))
        out.append(g)
M = pd.concat(out, ignore_index=True); M["vix"] = vix.reindex(M.day, method="ffill").to_numpy(); M["spx_dd"] = (spx / spx.rolling(252).max() - 1).reindex(M.day, method="ffill").to_numpy()
M = M.merge(nq[["Symbol", "Sector", "Industry"]].rename(columns={"Symbol": "ticker"}), on="ticker", how="left") if "Sector" in nq else M
M.to_parquet(D / "one_cases.parquet"); print(len(M), M.groupby("era").ticker.nunique().to_dict(), list(M.columns))
