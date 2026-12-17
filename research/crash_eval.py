import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from sim import HERE
from sklearn.ensemble import HistGradientBoostingClassifier as GB
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from entry_study import net_returns
d = pd.read_parquet(HERE / "data" / "crash_panel.parquet"); d["lvol"] = np.log(d.rv63); d["ldv"] = np.log(d.dv20)
d["miss"] = d["first_0.1"] > 126; d["crash"] = d.miss & (d.end_126 < -.3); d["y"] = net_returns(np.where(d.miss, d.end_126.astype(float), .1), 2000)
SKIP = {"day", "ticker", "miss", "crash", "y", "first_0.05", "first_0.1", "end_126", "filled", "rv63", "dv20", "vix"}; ALL = [c for c in d if c not in SKIP]
SETS = {"vol+score": ["lvol", "rank"], "CHS distress": ["ni_mc", "lev", "cash_mc", "ex63", "ex252", "vol252", "lmc", "bm", "lprice"], "events only": [c for c in ALL if c.startswith("ev_")] + ["rsplit3y"],
        "price/skew": ["lvol", "vol252", "ncskew", "var1", "min21", "max21", "ex21", "ex63", "ex252", "ret36m", "dd252", "dturn", "illiq", "ldv"], "everything": ALL}
def model(k): return make_pipeline(SimpleImputer(strategy="median"), QuantileTransformer(output_distribution="normal", subsample=100000, random_state=0), LogisticRegression(C=.01, max_iter=300)) if k == "logit" else GB(max_iter=150, learning_rate=.04, max_leaf_nodes=12, min_samples_leaf=3000, l2_regularization=10, random_state=0)
def wauc(s, y, day):  # AUC of the within-day order
    r = pd.Series(s).groupby(np.asarray(day)).rank(pct=True).to_numpy(); return roc_auc_score(y, r)
def run(tr, te, tag, only=None):
    u = te[(te.rv63 >= .8) & (te["rank"] >= .3)]; sig = (u.vix >= 24.5).to_numpy(); print(f"\n== {tag}: train {len(tr)} test {len(u)} miss {u.miss.mean():.3f} crash {u.crash.mean():.3f} | signal miss {u.miss[sig].mean():.3f} crash {u.crash[sig].mean():.3f}"); P = {}
    for tgt in ("miss", "crash"):
        for nm, fs in SETS.items():
            for k in ("logit", "gbm"):
                if only and (tgt, nm, k) not in only: continue
                s = model(k).fit(tr[fs], tr[tgt]).predict_proba(u[fs])[:, 1]; P[(tgt, nm, k)] = s; r = pd.Series(s, u.index).groupby(u.day).rank(pct=True).to_numpy(); o = []
                for lab, m in (("all", np.ones(len(u), bool)), ("signal", sig)):
                    keep = m & (r <= .7); o.append(f"{lab}: AUC miss {wauc(s[m], u.miss[m], u.day[m]):.3f} crash {wauc(s[m], u.crash[m], u.day[m]):.3f}, drop riskiest 30%: net {u.y[m].mean():+.4f}->{u.y[keep].mean():+.4f} miss {u.miss[m].mean():.3f}->{u.miss[keep].mean():.3f} crash {u.crash[m].mean():.3f}->{u.crash[keep].mean():.3f}")
                print(f"{tgt:5s} {nm:13s} {k:5s} | " + " | ".join(o), flush=True)
    return u, P
if __name__ == "__main__":
    run(d[d.day < "2017-07"], d[(d.day >= "2018") & (d.day < "2021")], "train 2013-17 validate 2018-20")
