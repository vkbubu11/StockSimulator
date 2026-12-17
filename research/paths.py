"""Árfolyampályák a vételtől 504 napig a vizsgált cégkörökre -> data/paths.npz + data/paths.parquet
old: 1998–2012, vol >= 80%, forgalom >= 20M USD (nagyság-helyettesítő, pontszám még nincs); new: 2013 óta vol >= 80%, pontszám >= 70%, cégérték >= 2 mrd USD."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from fundamentals import days
from sim import HERE
D = HERE / "data"; TM = 504; A, B = pd.read_parquet(D / "prices_9813.parquet"), pd.read_parquet(D / "prices_all.parquet"); m = pd.read_parquet(D / "macro.parquet"); vix, spx = m["^VIX"], m["^GSPC"]
c = pd.read_parquet(D / "crash_panel.parquet", columns=["day", "ticker", "rv63", "rank", "lmc", "dv20"]); c = c[(c.rv63 >= .8) & (c["rank"] >= .7) & (c.lmc >= np.log(2e9))]; W = {k: g for k, g in c.groupby("ticker")}
E = pd.read_parquet(D / "events.parquet"); E = E[E["items"].fillna("").str.contains(r"2\.02")]; EG = {k: np.unique(days(g.filed)) for k, g in E.groupby("ticker")}
nq = pd.read_csv(D / "nasdaq.csv", keep_default_na=False); spac = set(nq.loc[nq["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"]); O, H, L, C, M = [], [], [], [], []
for era, P in (("old", A), ("new", B)):
    for tk in P["Close"].columns:
        if tk.startswith("^") or tk in spac or tk in ("SPY", "IWM") or (era == "new" and tk not in W): continue
        x = pd.DataFrame({f: P[f][tk].astype(float) for f in ("Open", "High", "Low", "Close", "Volume")}).dropna(); x = x[(x > 0).all(axis=1)]
        if len(x) < 200 or (x.Close.pct_change() > 9).any(): continue
        lr = np.log(x.Close).diff(); rv = lr.rolling(63).std() * np.sqrt(252); dv = (x.Close * x.Volume).rolling(20).median(); mk = np.log(spx).diff().reindex(x.index).fillna(0); beta = (lr.rolling(252, min_periods=100).cov(mk) / mk.rolling(252, min_periods=100).var()).clip(0, 4); ex = lr - beta.shift(1) * mk
        ok = (rv >= .8) & (dv >= 2e7) & (x.index >= "1998-06-01") & (x.index <= "2012-12-31") if era == "old" else pd.Series(x.index.isin(W[tk].day), x.index); i = np.where(ok.to_numpy())[0]; i = i[i + 127 < len(x)]
        if not len(i): continue
        ev = EG.get(tk, np.array([], int)); di = days(x.index[i]); nx = np.searchsorted(ev, di, "right"); fwd = np.where(nx < len(ev), ev[np.minimum(nx, len(ev) - 1)] if len(ev) else 0, -1); pos = np.where(fwd > 0, np.searchsorted(days(x.index), fwd), -1) - i - 1; pv = np.where(nx > 0, di - (ev[np.maximum(nx - 1, 0)] if len(ev) else 0), -1)
        er = pd.Series(0.0, x.index)  # idiosyncratic 2-day move around each earnings release
        for e in ev:
            k = np.searchsorted(days(x.index), e)
            if 0 < k < len(x) - 1: er.iloc[min(k + 1, len(x) - 1)] = ex.iloc[k:k + 2].sum()
        e0 = x.Open.to_numpy()[i + 1]; pad = lambda z: np.r_[z, np.full(TM, np.nan)]; ix = i[:, None] + 1 + np.arange(TM)
        for a, f in ((O, "Open"), (H, "High"), (L, "Low"), (C, "Close")): a.append((pad(x[f].to_numpy())[ix] / e0[:, None]).astype("float32"))
        last = er.replace(0, np.nan).ffill(limit=70)
        M.append(pd.DataFrame({"day": x.index[i], "ticker": tk, "era": era, "rv": rv.iloc[i].to_numpy(), "dv": dv.iloc[i].to_numpy(), "next_earn": np.where(fwd > 0, pos, 999), "since_earn": pv, "ex5": ex.rolling(5).sum().iloc[i].to_numpy(), "ex21": ex.rolling(21).sum().iloc[i].to_numpy(), "ex63": ex.rolling(63).sum().iloc[i].to_numpy(), "ret63": lr.rolling(63).sum().iloc[i].to_numpy(), "minex21": ex.rolling(21).min().iloc[i].to_numpy(), "minex63": ex.rolling(63).min().iloc[i].to_numpy(), "earn_move": last.iloc[i].to_numpy(), "beta": beta.iloc[i].to_numpy(), "dd": (x.Close / x.Close.rolling(252, min_periods=100).max() - 1).iloc[i].to_numpy()}))
M = pd.concat(M, ignore_index=True); M["vix"] = vix.reindex(M.day).to_numpy(); M.to_parquet(D / "paths.parquet"); np.savez(D / "paths.npz", **{k: np.concatenate(v) for k, v in (("O", O), ("H", H), ("L", L), ("C", C))}); print(len(M), M.groupby("era").ticker.nunique().to_dict(), M[M.vix >= 24.5].groupby("era").size().to_dict(), "next earnings known", (M.next_earn < 999).groupby(M.era).mean().round(2).to_dict())
