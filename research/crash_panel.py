import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from entry_study import ticker_cases
from fundamentals import features, split_cum, days, MAX_AGE
from sim import HERE
P = pd.read_parquet(HERE / "data" / "prices_all.parquet"); ok = P["Close"]["SPY"].notna(); P = P[ok]
F = pd.read_parquet(HERE / "data" / "fundamentals.parquet"); q = pd.read_parquet(HERE / "data" / "fund_scores.parquet"); E = pd.read_parquet(HERE / "data" / "events.parquet")
spy = np.log(P["Adj Close"]["SPY"].astype(float)).diff(); vix = P["Close"]["^VIX"].ffill()
it = E["items"].fillna("")
EV = {"nt": E.form.str.startswith("NT 10-"), "delist": it.str.contains(r"3\.01"), "restate": it.str.contains(r"4\.02"), "auditor": it.str.contains(r"4\.01"),
      "execs": it.str.contains(r"5\.02"), "unreg": it.str.contains(r"3\.02"), "impair": it.str.contains(r"2\.06"), "offer": E.form.str.startswith("424B"), "shelf": E.form.str.match(r"S-3|S-1"), "k8": E.form.str.startswith("8-K"), "earn": it.str.contains(r"2\.02")}
for k, v in EV.items(): E[k] = v
EG = dict(tuple(E.sort_values("filed").groupby("ticker"))); QG = dict(tuple(q.groupby("ticker"))); parts = []
FU = ["ni_t", "cash", "equity", "roa_t", "cop", "roe_q", "gp_a", "lev", "burn", "issue", "sue_rev", "sue_ni", "rev_g", "asset_g", "accr", "fscore", "gm_chg"]
for tk, g in F[F.ticker.isin(QG)].groupby("ticker"):
    o, h, l, c, v = (P[f][tk].astype(float) for f in ("Open", "High", "Low", "Close", "Volume"))
    d = ticker_cases(o, h, l, c, v=v, gains=(0.05, 0.1), stops=(126,))
    if d is None: continue
    cum = split_cum(P["Stock Splits"][tk]); feats, sh = features(g, cum)
    if not feats: continue
    a = P["Adj Close"][tk].astype(float).reindex(c.dropna().index); lr = np.log(a).diff(); ex = lr - spy.reindex(a.index); cc = c.reindex(a.index); dv = (cc * v.reindex(a.index))
    X = pd.DataFrame({"vol252": lr.rolling(252, min_periods=120).std(), "ncskew": -ex.rolling(252, min_periods=120).skew(), "var1": lr.rolling(252, min_periods=120).quantile(.01), "min21": lr.rolling(21).min(), "max21": lr.rolling(21).max(),
        "ex21": ex.rolling(21).sum(), "ex63": ex.rolling(63).sum(), "ex252": ex.rolling(252, min_periods=120).sum(), "ret36m": np.log(a / a.shift(756)), "dd252": cc / cc.rolling(252, min_periods=100).max() - 1,
        "dturn": np.log(dv.rolling(20).mean() / dv.rolling(126, min_periods=60).mean()), "illiq": np.log((lr.abs() / dv.replace(0, np.nan)).rolling(63, min_periods=40).mean())}, index=a.index)
    d = d.join(X); d = d[(d.rv63 >= .5) & (d.dv20 >= 1e6) & (d.index >= "2013-01-01")]
    if not len(d): continue
    di = days(d.index); t = np.array([r["t"] for r in feats]); k = np.searchsorted(t, di, side="left") - 1
    best = np.array([max(range(max(0, z - 3), z + 1), key=lambda y: feats[y]["e"]) if z >= 0 else -1 for z in range(-1, len(feats))])[k + 1]
    ee = np.array([feats[b]["e"] if b >= 0 else -10**6 for b in best]); fr = pd.DataFrame(feats)[FU].to_numpy(float)
    M = np.where(((best >= 0) & (di - ee <= MAX_AGE))[:, None], fr[np.maximum(best, 0)], np.nan)
    for j, f in enumerate(FU): d[f] = M[:, j]
    S = sorted((e, f, v) for e, (v, f) in sh.items() if v > 0); end = cum(10**6)
    if S:
        se, sf, sv = (np.array(z, float) for z in zip(*S)); sadj = sv * np.exp(end - np.array([cum(z) for z in se]))
        ki = np.array([np.where((sf < x) & (x - se < 400))[0][-1] if ((sf < x) & (x - se < 400)).any() else -1 for x in di]); n = np.where(ki >= 0, sadj[np.maximum(ki, 0)], np.nan)
    else: n = np.full(len(d), np.nan)
    px = cc.reindex(d.index).to_numpy(); mc = px * n; d["lmc"] = np.log(mc); d["lprice"] = np.log(np.minimum(px * np.exp(end - np.array([cum(z) for z in di])), 15))
    for new, f in (("ni_mc", "ni_t"), ("cash_mc", "cash"), ("bm", "equity")): d[new] = d[f] / mc
    d["turn"] = np.log(d.dv20 / mc); d = d.drop(columns=["ni_t", "cash", "equity"])
    sp = P["Stock Splits"][tk]; rs = days(sp.index[(sp > 0) & (sp < 1)]); d["rsplit3y"] = np.searchsorted(rs, di, "right") - np.searchsorted(rs, di - 1095, "right")
    e = EG.get(tk)
    for nm, win in (("nt", 365), ("delist", 365), ("restate", 365), ("auditor", 365), ("execs", 180), ("unreg", 365), ("impair", 365), ("offer", 180), ("shelf", 365), ("k8", 90)):
        fd = days(e.filed[e[nm]]) if e is not None else np.array([], int)
        d["ev_" + nm] = np.searchsorted(fd, di, "left") - np.searchsorted(fd, di - win, "left")  # filed before the decision day
    fd = days(e.filed[e["earn"]]) if e is not None else np.array([], int); z = np.searchsorted(fd, di, "left") - 1
    d["since_earn"] = np.where(z >= 0, di - fd[np.maximum(z, 0)] if len(fd) else np.nan, np.nan)
    d = d.rename_axis("day").reset_index().astype({"day": "datetime64[ns]"})
    d = pd.merge_asof(d, QG[tk][["date", "rank"]].sort_values("date").astype({"date": "datetime64[ns]"}), left_on="day", right_on="date", tolerance=pd.Timedelta(days=40)).drop(columns="date")
    fl = d.select_dtypes("float64").columns; d[fl] = d[fl].astype("float32"); parts.append(d.assign(ticker=tk))
d = pd.concat(parts, ignore_index=True); d["vix"] = vix.reindex(d.day).to_numpy("float32"); d.to_parquet(HERE / "data" / "crash_panel.parquet")
print(d.shape, d.ticker.nunique()); print(d[[c for c in d if c.startswith("ev_")]].gt(0).mean().round(3).to_dict()); print(d.isna().mean()[lambda x: x > .1].round(2).to_dict())
