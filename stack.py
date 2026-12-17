"""Második réteg: gépi tanuló finomítás a szimuláció esélyére. Futtatás: python stack.py (a backtest.py után)

A visszamérés minden előrejelzéséhez hozzáteszi az akkor ismert piaci és részvény-állapotot (VIX szintje és
lejárati görbéje, a részvény volatilitás-rezsimje, momentum, a célár távolsága szórásegységben, a piac esése a
csúcsától), és gradient boosting modellt tanít, ami a szimuláció esélyét ezek alapján finomítja.
Évről évre előre haladva méri (2018-tól minden évet csak az addig lezárult előrejelzésekből tanított modellel),
és csak akkor kerül élesbe, ha a Brier-pontszám javul. Kimenet: data/stack_<fajta>.joblib és weights.json "stack",
valamint a találati arány magabiztossági sávonként ("accuracy").
"""
import json

import joblib
import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import HistGradientBoostingClassifier

from backtest import HORIZONS, KINDS, RESULTS, WF_FROM, brier
from sim import (HERE, STACK_FEATS, VERDICT_HORIZONS, WEIGHTS_FILE, empirical_paths, empirical_prob, final_prob, load_weights, stack_matrix,
                 state_frame, vol_bucket, yf_download)

BANDS = [(0, .1), (.1, .2), (.2, .35), (.35, .65), (.65, .8), (.8, .9), (.9, 1.0001)]
SELECT_UNTIL = pd.Timestamp("2023-01-01")  # thresholds are chosen on earlier years and checked on later, unseen ones


G_EDGES = [0.035, 0.075, 0.175, 0.35]  # target size groups: <=3%, 5%, 10-15%, 20-30%, 50%+


def cell_verdicts(wf, pcol, ycol, goal=0.9, n_vol=3, g_edges=None):
    """Határozott válasz küszöbei csoportonként: horizont × volatilitási csoport (n_vol db, harmadolva vagy ötödölve)
    × opcionálisan a célár nagysága (g_edges). A küszöböket a SELECT_UNTIL előtti évekből választja, és csak azt az
    oldalt hagyja bekapcsolva, amelyik a későbbi, addig nem látott években is legalább `goal` arányban helyes volt
    (legalább 30 esetből)."""
    cuts = [float(x) for x in np.quantile(wf.loc[wf["date"] < SELECT_UNTIL, "rv"], np.arange(1, n_vol) / n_vol)]
    wf = wf.assign(_vb=np.searchsorted(cuts, wf["rv"].to_numpy()),
                   _gb=np.searchsorted(g_edges, wf["mult"].to_numpy() - 1) if g_edges else 0,
                   _size=np.searchsorted(G_EDGES, wf["mult"].to_numpy() - 1) if "mult" in wf else 0)
    groups = {k: g for k, g in wf.groupby(["h", "_vb", "_gb"])}
    cells, hits, sizes, total = {}, [], [], 0
    for h in HORIZONS:
        for vb in range(n_vol):
            for gb in range(len(g_edges) + 1 if g_edges else 1):
                g = groups.get((h, vb, gb), wf.iloc[:0])
                s_, v_ = g[g["date"] < SELECT_UNTIL], g[g["date"] >= SELECT_UNTIL]
                # select with a 2-point safety margin, so noise in the later years rarely drags a group below the goal
                th = verdict_thresholds(s_[pcol].to_numpy(), s_[ycol].to_numpy(), goal + 0.02, min_n=100) if len(s_) else {}
                c = {"yes_from": None, "no_until": None}
                for side, key, cond in (("yes", "yes_from", lambda p, t: p >= t), ("no", "no_until", lambda p, t: p <= t)):
                    t = th.get(key)
                    if t is None:
                        continue
                    m = cond(v_[pcol].to_numpy(), t)
                    ok = v_[ycol].to_numpy()[m] == (1 if side == "yes" else 0)
                    c[f"{side}_val_n"], c[f"{side}_val_correct"] = int(m.sum()), float(ok.mean()) if m.any() else None
                    if m.sum() >= 30 and ok.mean() >= goal:
                        c[key] = t
                        hits += list(ok)
                        sizes += list(v_["_size"].to_numpy()[m])
                c["val_n"] = int(len(v_))
                total += len(v_)
                cells[f"{h}|{vb}|{gb}" if g_edges else f"{h}|{vb}"] = c
    hits, sizes = np.array(hits, float), np.array(sizes)
    by_size = {str(g): {"correct": float(hits[sizes == g].mean()), "n": int((sizes == g).sum())}
               for g in range(len(G_EDGES) + 1) if (sizes == g).sum() >= 100}
    return {"vol_cuts": cuts, "g_edges": g_edges, "cells": cells, "goal": goal, "select_until": str(SELECT_UNTIL.date()),
            "val_coverage": len(hits) / total if total else 0.0, "val_correct": float(hits.mean()) if len(hits) else None,
            "val_n": int(total), "val_correct_by_size": by_size}


def best_verdicts(wf, pcol, ycol, goal=0.9):
    """A durva (3 volatilitási csoport) és a finom (5 csoport × célár-nagyság) beosztás közül az, amelyik a későbbi
    években több kérdésre ad legalább `goal` arányban helyes határozott választ."""
    options = {"3 volatilitási csoport": cell_verdicts(wf, pcol, ycol, goal),
               "5 volatilitási csoport × célár-nagyság": cell_verdicts(wf, pcol, ycol, goal, 5, G_EDGES)}
    # admissible only if the definite answers are right at least `goal` of the time for every target size, not just
    # on average (easy small targets must not hide weaker large-target answers)
    ok = {k: v for k, v in options.items() if (v["val_correct"] or 0) >= goal
          and all(x["correct"] >= goal for x in v["val_correct_by_size"].values())}
    name = max(ok or options, key=lambda k: (ok or options)[k]["val_coverage"])
    return options[name] | {"scheme": name, "compared": {k: {"val_coverage": v["val_coverage"], "val_correct": v["val_correct"],
                                                           "by_size": v["val_correct_by_size"]} for k, v in options.items()}}


def guaranteed_verdicts(wf, pcol, ycol, goal=0.9, delta=0.05):
    """Garantált hibakorlátú (SGR) küszöbök, adaptív (ACI) célhibával, 2023-tól negyedévente előre haladva mérve.
    Csoportok: horizont × 5 volatilitási csoport × célár-nagyság (a vol-határok a 2023 előtti évekből)."""
    from selective import aci_walk, cell_thresholds
    cuts = [float(x) for x in np.quantile(wf.loc[wf["date"] < SELECT_UNTIL, "rv"], np.arange(1, 5) / 5)]
    d = wf.assign(_vb=np.searchsorted(cuts, wf["rv"].to_numpy()), _gb=np.searchsorted(G_EDGES, wf["mult"].to_numpy() - 1),
                  _size=np.searchsorted(G_EDGES, wf["mult"].to_numpy() - 1))
    keys = ["h", "_vb", "_gb"]
    walk = aci_walk(d, pcol, ycol, keys, SELECT_UNTIL.strftime("%Y-%m"), 1 - goal, delta=delta)
    runs = {}
    for gamma, r in walk.items():
        a = r.pop("answered")
        by = {str(g): {"correct": float((x["_ans"] == x[ycol]).mean()), "n": int(len(x))} for g, x in a.groupby("_size") if len(x) >= 100}
        runs[gamma] = r | {"by_size": by, "ok": (r["correct"] or 0) >= goal and all(v["correct"] >= goal for v in by.values()),
                           "_answered": a}
    ok = {g: r for g, r in runs.items() if r["ok"]}
    gamma = max(ok or runs, key=lambda g: (ok or runs)[g]["coverage"])
    best = runs[gamma]
    done = d[d["resolved"] < pd.Timestamp.today().normalize()]
    cells = cell_thresholds(done, pcol, ycol, keys, 1 - goal if float(gamma) == 0 else best["alpha_end"], delta)
    a = best["_answered"]
    a = a.assign(_key=a[keys].astype(int).astype(str).agg("|".join, axis=1))
    for k, x in a.groupby("_key"):  # per-group results of the forward test, for the app's explanation
        for side, val in (("yes", 1), ("no", 0)):
            z = x[x["_ans"] == val]
            if len(z) and k in cells:
                cells[k][f"{side}_val_n"], cells[k][f"{side}_val_correct"] = int(len(z)), float((z[ycol] == val).mean())
    return {"method": "SGR+ACI", "vol_cuts": cuts, "g_edges": G_EDGES, "cells": cells, "goal": goal, "delta": delta,
            "gamma": float(gamma), "alpha": best["alpha_end"], "select_until": str(SELECT_UNTIL.date()),
            "val_coverage": best["coverage"], "val_correct": best["correct"], "val_n": best["n"],
            "val_correct_by_size": best["by_size"],
            "gammas": {g: {k: v for k, v in r.items() if not k.startswith("_")} for g, r in runs.items()}}


def new_model():
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=300,
                                          l2_regularization=1.0, random_state=0)


def with_state(res):
    """Állapotjelzők + a részvény saját múltbeli elérési gyakorisága minden előrejelzéshez (csak az akkor ismert adatból)."""
    tickers = sorted(res["ticker"].unique())
    raw = yf_download(tickers + ["SPY", "^VIX", "^VIX3M"], start="2005-01-01")
    px = raw["Close"]
    frames, emps = [], []
    for tk, g in res.groupby("ticker"):
        if tk not in px:
            continue
        c = px[tk].dropna()
        st = state_frame(c, px["SPY"], px["^VIX"], px["^VIX3M"])
        frames.append(st.assign(ticker=tk).rename_axis("date").reset_index())
        mats = empirical_paths(c, raw["High"][tk].reindex(c.index).fillna(c))
        pos = c.index.get_indexer(g["date"])
        emps.append(pd.DataFrame({f"emp_{k}": [empirical_prob(mats, k, i, int(h), m - 1) if i >= 0 else np.nan
                                               for i, h, m in zip(pos, g["h"], g["mult"])] for k in KINDS}, index=g.index))
    return res.join(pd.concat(emps)).merge(pd.concat(frames), on=["ticker", "date"], how="left")


def logit(p):
    q = np.clip(np.asarray(p, float), 0.002, 0.998)
    return np.log(q / (1 - q))


def logistic_fit(X, y, ridge=1e-4):
    """Logisztikus regresszió Newton-módszerrel (kevés paraméter, nincs túltanulás-veszély)."""
    w = np.zeros(X.shape[1])
    for _ in range(60):
        q = 1 / (1 + np.exp(-X @ w))
        step = np.linalg.solve(X.T @ (X * (q * (1 - q))[:, None]) + ridge * np.eye(len(w)), X.T @ (y - q) - ridge * w)
        w += step
        if np.abs(step).max() < 1e-9:
            break
    return w


def blend_X(d, kind):
    lp, le, lh = logit(d[f"p_{kind}"]), logit(d[f"emp_{kind}"]), np.log(d["h"].to_numpy(float) / 21)
    return np.column_stack([np.ones(len(d)), lp, le, lp * lh, le * lh])


def fit_spec(train, kind, method):
    """A végső esély paraméterei a tanító adatból (sim.final_prob alkalmazza őket)."""
    if method == "blend":
        return {"method": "blend", "coef": logistic_fit(blend_X(train, kind), train[f"y_{kind}"].to_numpy(float)).tolist()}
    cuts = [float(x) for x in np.quantile(train["rv"], [1 / 3, 2 / 3])]
    cells = {}
    for (h, vb), g in train.assign(vb=train["rv"].map(lambda x: vol_bucket(x, cuts))).groupby(["h", "vb"]):
        if len(g) >= 500:
            a, b = logistic_fit(np.column_stack([np.ones(len(g)), logit(g[f"p_{kind}"])]), g[f"y_{kind}"].to_numpy(float))
            cells[f"{h}|{vb}"] = {"a": float(a), "b": float(b)}
    return {"method": "group", "vol_cuts": cuts, "cells": cells}


def apply_spec(d, kind, spec):
    emp = d[f"emp_{kind}"].to_numpy(float) if spec.get("method") == "blend" else None
    if spec.get("method") == "group":  # vectorised version of final_prob's per-cell Platt correction
        hs = np.array(VERDICT_HORIZONS)[np.abs(np.log(d["h"].to_numpy(float)[:, None] / np.array(VERDICT_HORIZONS))).argmin(1)]
        keys = pd.Series(hs.astype(str)) + "|" + pd.Series(np.searchsorted(spec["vol_cuts"], d["rv"].to_numpy()).astype(str))
        a = keys.map(lambda k: spec["cells"].get(k, {}).get("a", np.nan)).to_numpy(float)
        b = keys.map(lambda k: spec["cells"].get(k, {}).get("b", np.nan)).to_numpy(float)
        p = d[f"p_{kind}"].to_numpy(float)
        return np.where(np.isnan(a), p, 1 / (1 + np.exp(-(np.nan_to_num(a) + np.nan_to_num(b, nan=1.0) * logit(p)))))
    return final_prob(d[f"p_{kind}"].to_numpy(float), emp, d["h"].to_numpy(float), None, spec)


def verdict_thresholds(p, y, goal=0.9, min_n=200):
    """Határozott válasz küszöbei: "eléri", ha p >= yes_from, "nem éri el", ha p <= no_until; mindkét oldalon a
    lehető legtöbb kérdést lefedve úgy, hogy a visszamérésben a tippek legalább `goal` arányban helyesek legyenek."""
    yes = next(((t, float(y[p >= t].mean()), int((p >= t).sum())) for t in np.arange(0.5, 1.0, 0.01)
                if (p >= t).sum() >= min_n and y[p >= t].mean() >= goal), (None, None, 0))
    no = next(((t, float(1 - y[p <= t].mean()), int((p <= t).sum())) for t in np.arange(0.5, 0.0, -0.01)
               if (p <= t).sum() >= min_n and 1 - y[p <= t].mean() >= goal), (None, None, 0))
    covered = ((p >= yes[0]) if yes[0] is not None else np.zeros(len(p), bool)) | \
              ((p <= no[0]) if no[0] is not None else np.zeros(len(p), bool))
    return {"goal": goal, "yes_from": None if yes[0] is None else round(float(yes[0]), 2), "yes_correct": yes[1], "yes_n": yes[2],
            "no_until": None if no[0] is None else round(float(no[0]), 2), "no_correct": no[1], "no_n": no[2],
            "coverage": float(covered.mean()),
            "covered_correct": float(((p[covered] >= .5) == y[covered]).mean()) if covered.any() else None}


def accuracy_table(p, y):
    rows = []
    for lo, hi in BANDS:
        s = (p >= lo) & (p < hi)
        if s.sum() >= 50:
            rows.append({"lo": lo, "hi": min(hi, 1.0), "share": float(s.mean()), "correct": float(((p[s] >= .5) == y[s]).mean()),
                         "n": int(s.sum())})
    conf = (p >= .8) | (p <= .2)
    return {"bands": rows, "overall": float(((p >= .5) == y).mean()), "confident_share": float(conf.mean()),
            "verdict": verdict_thresholds(p, y),
            "confident_correct": float(((p[conf] >= .5) == y[conf]).mean()) if conf.any() else None}


def main():
    W = load_weights()
    bt = W.get("backtest", {})
    main_variant = "T" if bt.get("use_tfm") else "H" if bt.get("use_har") else "A"
    res = pd.read_csv(RESULTS, parse_dates=["date"], keep_default_na=False, na_values=[""])  # "NA" is a ticker
    A = with_state(res[res["variant"] == main_variant]).dropna(subset=STACK_FEATS[4:])
    if A.empty:
        raise RuntimeError("Nincs kiértékelhető visszamérési adat (hiányzó árfolyamok?); futtasd újra a backtest.py-t.")
    A["resolved"] = A["date"] + pd.to_timedelta(A["h"] * 7 / 5 + 4, unit="D")
    out, acc, verdicts, finals = {}, {}, {}, {}
    for kind in KINDS:
        pk, yk = f"p_{kind}", f"y_{kind}"
        Ak = A.dropna(subset=[f"emp_{kind}"])
        preds = []
        for year in range(WF_FROM, int(Ak["date"].dt.year.max()) + 1):
            start = pd.Timestamp(year, 1, 1)
            train, test = Ak[Ak["resolved"] < start], Ak[(Ak["date"] >= start) & (Ak["date"] < pd.Timestamp(year + 1, 1, 1))]
            if len(train) < 5000 or not len(test):
                continue
            m = new_model().fit(stack_matrix(train, train[pk], train["h"], train["mult"]), train[yk])
            preds.append(test.assign(
                p_stack=m.predict_proba(stack_matrix(test, test[pk], test["h"], test["mult"]))[:, 1],
                p_group=apply_spec(test, kind, fit_spec(train, kind, "group")),
                p_blend=apply_spec(test, kind, fit_spec(train, kind, "blend"))))
        wf = pd.concat(preds)
        y = wf[yk].to_numpy()
        cand = {"model": wf[pk].to_numpy(), "group": wf["p_group"].to_numpy(), "blend": wf["p_blend"].to_numpy(),
                "stack": wf["p_stack"].to_numpy()}
        scores = {k: brier(v, y) for k, v in cand.items()}
        best = min(scores, key=scores.get)
        out[kind] = {"use": best == "stack", "brier_model": scores["model"], "brier_stack": scores["stack"],
                     "acc_model": float(((cand["model"] >= .5) == y).mean()), "acc_stack": float(((cand["stack"] >= .5) == y).mean()),
                     "n": int(len(y)), "test_from": f"{WF_FROM}-01-01", "scores": scores, "chosen": best,
                     "accuracy_by_method": {k: float(((v >= .5) == y).mean()) for k, v in cand.items()}}
        acc[kind] = accuracy_table(cand[best], y)
        static = best_verdicts(wf.assign(p_final=cand[best]), "p_final", yk)
        guaranteed = guaranteed_verdicts(wf.assign(p_final=cand[best]), "p_final", yk)
        static_ok = (static["val_correct"] or 0) >= 0.9 and all(x["correct"] >= 0.9 for x in static["val_correct_by_size"].values())
        # the guaranteed version wins unless it fails the 90% check; on equal footing it is the safer promise
        verdicts[kind] = (guaranteed if guaranteed["gammas"][str(guaranteed["gamma"])]["ok"] or not static_ok else static) | {
            "alternatives": {"rögzített küszöbök (2023 előtt választva)": {"val_coverage": static["val_coverage"],
                                                                           "val_correct": static["val_correct"]},
                             "garantált hibakorlát + adaptív küszöb": {"val_coverage": guaranteed["val_coverage"],
                                                                       "val_correct": guaranteed["val_correct"]}}}
        done = Ak[Ak["resolved"] < pd.Timestamp.today().normalize()]  # final parameters: every resolved forecast
        finals[kind] = fit_spec(done, kind, best) if best in ("group", "blend") else {"method": "model"}
        if best == "stack":
            joblib.dump(new_model().fit(stack_matrix(done, done[pk], done["h"], done["mult"]), done[yk]),
                        HERE / "data" / f"stack_{kind}.joblib")
        print(kind, json.dumps({k: out[kind][k] for k in ("scores", "chosen", "accuracy_by_method")}),
              "verdict:", json.dumps({k: verdicts[kind].get(k) for k in ("method", "scheme", "alternatives", "gamma", "alpha",
                                                                         "val_coverage", "val_correct", "val_n")}, ensure_ascii=False))
    W = load_weights()
    W["stack"], W["accuracy"], W["verdict"] = {"kinds": out, "features": STACK_FEATS, "variant": main_variant}, acc, verdicts
    W["final_prob"] = finals
    WEIGHTS_FILE.write_text(json.dumps(W, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
