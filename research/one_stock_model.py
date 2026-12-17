"""Évről évre előre haladó modell (csak a múltból tanul): melyik cég nem éri el a +10%-ot 126 napon belül. -> data/one_pred.parquet"""
import sys
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as G
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
M = pd.read_parquet("data/one_cases.parquet"); M = M[M.dv >= 5e6].reset_index(drop=True); D = M.day
M["y"] = np.where((M.t10 > 0) & (M.t10 <= 126), 0.0, np.where(M.seen >= 126, 1.0, np.nan))
day = M.drop_duplicates("day").set_index("day").sort_index()
M["br"] = D.map(M.groupby("day").sma200.apply(lambda x: (x > 0).mean())); M["mdd"] = D.map(M.groupby("day").dd.median()); M["ldv"] = np.log(M.dv); M["lmc"] = np.log(M.mc.where(M.mc > 0))
P = ["rv21", "rv63", "rv252", "iv252", "ldv", "beta", "dd", "ret5", "ret21", "ret63", "ret126", "ret252", "ret756", "ex63", "age", "sma200", "minex252"]
F = ["lmc", "sue_ni", "sue_rev", "rev_g", "rev_acc", "gp_a", "roe_q", "roa_t", "cop", "accr", "asset_g", "opm_chg", "lev", "burn", "issue", "fscore", "ep", "sp", "cfp", "fcfp", "bm", "rd_mc", "cash_mc", "rank"]
T = ["vix", "spx_dd", "br", "mdd"]
R = [f + "_r" for f in P + F]; M[R] = M.groupby("day")[P + F].rank(pct=True).to_numpy("float32")
sets = {"ár": (P + [f + "_r" for f in P], 2004), "ár+piac": (P + [f + "_r" for f in P] + T, 2004), "ár+fund": (P + F + R, 2016), "ár+fund+piac": (P + F + R + T, 2016)}
w = 1 / M.groupby("day").y.transform("size"); fear = M.vix >= 24.5
for nm, (X, y0) in sets.items():
    for kind in ("gbm", "lin"):
        p = pd.Series(np.nan, M.index)
        for Y in range(y0, 2027):
            s = pd.Timestamp(f"{Y}-01-01"); tr = (D < s - pd.Timedelta(days=190)) & M.y.notna() & (M.era == "new" if "fund" in nm else True); te = D.dt.year == Y
            if not te.any() or tr.sum() < 5000: continue
            mdl = G(max_iter=200, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=800, l2_regularization=5, random_state=0) if kind == "gbm" else make_pipeline(SimpleImputer(strategy="median"), QuantileTransformer(output_distribution="normal", subsample=50000, random_state=0), LogisticRegression(C=.01, max_iter=300))
            mdl.fit(M.loc[tr, X], M.y[tr], **({"sample_weight": w[tr]} if kind == "gbm" else {"logisticregression__sample_weight": w[tr] * 100})); p[te] = mdl.predict_proba(M.loc[te, X])[:, 1]
        M[f"p_{nm}_{kind}"] = p; z = M[p.notna() & M.y.notna()]; print(nm, kind, "AUC napon belül:", {k: round(np.average([roc_auc_score(g.y, g[f"p_{nm}_{kind}"]) for _, g in v.groupby("day") if 0 < g.y.sum() < len(g) and len(g) > 50]), 3) for k, v in z.groupby(np.where(z.day < "2013", "04-12", np.where(z.day < "2021", "13-20", "21-26")))}, flush=True)
M[["day", "ticker", "y", "vix", "spx_dd", "br", "mdd", "t10", "seen", "mae", "r126", "r252", "r504", "rv63", "rv252", "dv", "mc", "rank", "dd", "ni_t", "fcf_t", "era"] + [c for c in M if c.startswith("p_")]].to_parquet("data/one_pred.parquet")
